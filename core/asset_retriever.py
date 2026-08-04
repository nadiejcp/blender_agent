"""
Asset Retriever & Router Module (Phase 2 - 3D RAG)
Handles 3D asset searching using local SQLite database (created via create.sql/insert.sql)
and provides web search fallback if no database match is found.
"""

import os
import json
import sqlite3
import urllib.parse
import requests
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from core.decomposer import ComponentPlan, Component, Modifier

class AssetSearchResult:
    def __init__(
        self,
        found: bool,
        file_path: Optional[str] = None,
        object_name: Optional[str] = None,
        source: str = "none",
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.found = found
        self.file_path = file_path
        self.object_name = object_name
        self.source = source
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "found": self.found,
            "file_path": self.file_path,
            "object_name": self.object_name,
            "source": self.source,
            "metadata": self.metadata
        }

class BaseAssetRetriever(ABC):
    @abstractmethod
    def search(self, query: str) -> AssetSearchResult:
        """Search for a 3D asset using a text query."""
        pass

class DatabaseAssetRetriever(BaseAssetRetriever):
    """Searches local SQLite database for components matching the user/LLM model query."""
    def __init__(
        self,
        db_path: str = "database/components.db",
        create_sql: str = "database/create.sql",
        insert_sql: str = "database/insert.sql"
    ):
        self.db_path = db_path
        self.create_sql = create_sql
        self.insert_sql = insert_sql
        self.items: List[Dict[str, Any]] = []
        self._ensure_db_initialized()

    def _ensure_db_initialized(self):
        """Initialize database tables from create.sql and seed data from insert.sql if not existing."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='components'")
        table_exists = cursor.fetchone()
        if not table_exists:
            if os.path.exists(self.create_sql):
                with open(self.create_sql, "r", encoding="utf-8") as f:
                    cursor.executescript(f.read())
            if os.path.exists(self.insert_sql):
                with open(self.insert_sql, "r", encoding="utf-8") as f:
                    cursor.executescript(f.read())
            conn.commit()
        conn.close()

    def search(self, query: str) -> AssetSearchResult:
        """Query database components by name, suggested_query, or primitive_type."""
        if not query:
            return AssetSearchResult(found=False, source="database")

        q_lower = query.strip().lower()
        query_words = [w for w in q_lower.split() if len(w) > 1]

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT id, name, type, suggested_query, primitive_type, parent,
                       relative_location, relative_rotation, relative_scale, modifiers, color
                FROM components
            """)
            rows = cursor.fetchall()
        except Exception as e:
            print(f"[DatabaseRetriever Warning] SQL Query error: {e}")
            rows = []
        finally:
            conn.close()

        best_match = None
        best_score = 0

        for row in rows:
            comp_id, name, comp_type, sq, prim_type, parent, loc, rot, scale, mods, color = row
            score = 0

            name_clean = (name or "").lower()
            sq_clean = (sq or "").lower()
            prim_clean = (prim_type or "").lower()

            # Direct match bonus
            if q_lower == name_clean or q_lower == sq_clean:
                score += 10

            for word in query_words:
                if word in name_clean:
                    score += 4
                if word in sq_clean:
                    score += 3
                if word in prim_clean:
                    score += 2

            if score > best_score:
                best_score = score
                best_match = {
                    "id": comp_id,
                    "name": name,
                    "type": comp_type,
                    "suggested_query": sq,
                    "primitive_type": prim_type,
                    "parent": parent,
                    "relative_location": loc,
                    "relative_rotation": rot,
                    "relative_scale": scale,
                    "modifiers": mods,
                    "color": color
                }

        if best_match and best_score >= 2:
            return AssetSearchResult(
                found=True,
                file_path=None,
                object_name=best_match["name"],
                source="database",
                metadata=best_match
            )

        return AssetSearchResult(found=False, source="database")

    def save_component(self, component_data: Dict[str, Any]):
        """Persist a newly discovered component or web search asset into the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO components (name, type, suggested_query, primitive_type, parent, relative_location, relative_rotation, relative_scale, modifiers, color)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            component_data.get("name"),
            component_data.get("type", "retrieved_asset"),
            component_data.get("suggested_query"),
            component_data.get("primitive_type"),
            component_data.get("parent"),
            json.dumps(component_data.get("relative_location", [0.0, 0.0, 0.0])),
            json.dumps(component_data.get("relative_rotation", [0.0, 0.0, 0.0])),
            json.dumps(component_data.get("relative_scale", [1.0, 1.0, 1.0])),
            json.dumps(component_data.get("modifiers", [])),
            json.dumps(component_data.get("color", [0.8, 0.8, 0.8, 1.0]))
        ))
        conn.commit()
        conn.close()

# Alias for backwards compatibility
LocalLibraryRetriever = DatabaseAssetRetriever

class WebAssetRetriever(BaseAssetRetriever):
    """Searches the web (BlenderKit API / Web endpoints) when database search yields no matches."""
    def __init__(self, timeout: int = 5):
        self.timeout = timeout

    def search(self, query: str) -> AssetSearchResult:
        if not query:
            return AssetSearchResult(found=False, source="web_search")

        clean_query = query.strip()
        
        # 1. Primary Web Search: BlenderKit 3D Asset Web API
        try:
            url = f"https://www.blenderkit.com/api/v1/search/?query={urllib.parse.quote(clean_query)}&asset_type=model"
            resp = requests.get(url, timeout=self.timeout)
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                if results:
                    top = results[0]
                    name = top.get("name", clean_query)
                    asset_id = top.get("id")
                    file_url = f"https://www.blenderkit.com/asset-gallery-detail/{asset_id}/" if asset_id else None
                    return AssetSearchResult(
                        found=True,
                        file_path=file_url,
                        object_name=name,
                        source="web_search",
                        metadata={
                            "provider": "BlenderKit Web API",
                            "asset_id": asset_id,
                            "name": name,
                            "description": top.get("description", "")
                        }
                    )
        except Exception as e:
            print(f"[WebRetriever Warning] BlenderKit Web Search failed: {e}")

        # 2. Fallback Web Search: DuckDuckGo Web Endpoint
        try:
            search_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote('3d model ' + clean_query)}"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            resp = requests.get(search_url, headers=headers, timeout=self.timeout)
            if resp.status_code == 200 and "result__snippet" in resp.text:
                return AssetSearchResult(
                    found=True,
                    file_path=search_url,
                    object_name=f"Web Result for '{clean_query}'",
                    source="web_search",
                    metadata={
                        "provider": "DuckDuckGo Web Search",
                        "query": clean_query
                    }
                )
        except Exception as e:
            print(f"[WebRetriever Warning] DuckDuckGo Web Search failed: {e}")

        return AssetSearchResult(found=False, source="web_search")

# Alias for backwards compatibility
ExternalApiRetriever = WebAssetRetriever

class AssetRetrieverRouter:
    """Routes component queries: Database First -> Web Search Fallback -> Procedural Fallback."""
    def __init__(
        self,
        db_retriever: Optional[DatabaseAssetRetriever] = None,
        web_retriever: Optional[WebAssetRetriever] = None,
        local_retriever: Optional[DatabaseAssetRetriever] = None,
        external_retriever: Optional[WebAssetRetriever] = None
    ):
        self.db_retriever = db_retriever or local_retriever or DatabaseAssetRetriever()
        self.web_retriever = web_retriever or external_retriever or WebAssetRetriever()
        self.local_retriever = self.db_retriever
        self.external_retriever = self.web_retriever

    def resolve_plan(self, plan: ComponentPlan) -> ComponentPlan:
        """Processes ComponentPlan: queries database first; falls back to Web Search if not found in database."""
        for comp in plan.components:
            query = comp.suggested_query or comp.name

            # Step 1: Database Search & Matching
            res = self.db_retriever.search(query)

            if res.found:
                print(f"[AssetRouter Database Match] Found database record for component '{comp.name}': {res.object_name}")
                meta = res.metadata
                if meta:
                    if meta.get("primitive_type"):
                        comp.primitive_type = meta.get("primitive_type")
                    if meta.get("parent"):
                        comp.parent = meta.get("parent")
                    if meta.get("color"):
                        try:
                            comp.color = json.loads(meta["color"]) if isinstance(meta["color"], str) else meta["color"]
                        except Exception:
                            pass
                    if meta.get("relative_location"):
                        try:
                            comp.relative_location = json.loads(meta["relative_location"]) if isinstance(meta["relative_location"], str) else meta["relative_location"]
                        except Exception:
                            pass
                    if meta.get("relative_rotation"):
                        try:
                            comp.relative_rotation = json.loads(meta["relative_rotation"]) if isinstance(meta["relative_rotation"], str) else meta["relative_rotation"]
                        except Exception:
                            pass
                    if meta.get("relative_scale"):
                        try:
                            comp.relative_scale = json.loads(meta["relative_scale"]) if isinstance(meta["relative_scale"], str) else meta["relative_scale"]
                        except Exception:
                            pass
                    if meta.get("modifiers"):
                        try:
                            mods_data = json.loads(meta["modifiers"]) if isinstance(meta["modifiers"], str) else meta["modifiers"]
                            if isinstance(mods_data, list):
                                comp.modifiers = [Modifier(**m) if isinstance(m, dict) else m for m in mods_data]
                        except Exception:
                            pass

                comp.suggested_query = json.dumps({
                    "matched_in": "database",
                    "object_name": res.object_name,
                    "file_path": res.file_path
                })
            else:
                # Step 2: Database Miss -> Search the Web
                print(f"[AssetRouter Database Miss] No match in database for '{query}'. Initiating Web Search...")
                res = self.web_retriever.search(query)

                if res.found:
                    print(f"[AssetRouter Web Match] Found web result for '{query}': {res.object_name} ({res.file_path})")
                    comp.type = "retrieved_asset"
                    comp.suggested_query = json.dumps({
                        "matched_in": "web_search",
                        "object_name": res.object_name,
                        "file_path": res.file_path,
                        "metadata": res.metadata
                    })

                    # Save newly found web asset component into the database for future matching cache
                    try:
                        self.db_retriever.save_component({
                            "name": comp.name,
                            "type": "retrieved_asset",
                            "suggested_query": query,
                            "primitive_type": comp.primitive_type or "SPHERE",
                            "parent": comp.parent,
                            "relative_location": comp.relative_location,
                            "relative_rotation": comp.relative_rotation,
                            "relative_scale": comp.relative_scale,
                            "modifiers": [m.model_dump() for m in comp.modifiers],
                            "color": comp.color
                        })
                        print(f"[AssetRouter Database Cache] Cached web asset '{comp.name}' into database.")
                    except Exception as e:
                        print(f"[AssetRouter Warning] Failed to cache web asset to database: {e}")
                else:
                    # Step 3: Procedural Primitive Fallback if web search also yields nothing
                    print(f"[AssetRouter Fallback] No web search result for '{query}'. Falling back component '{comp.name}' to procedural primitive.")
                    comp.type = "procedural_primitive"
                    if not comp.primitive_type:
                        comp.primitive_type = "SPHERE" if "head" in comp.name.lower() or "eye" in comp.name.lower() else "CUBE"

        return plan

