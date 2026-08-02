"""
Asset Retriever & Router Module (Phase 2 - 3D RAG)
Handles 3D asset searching in local library / external API and provides fallback routing to procedural primitives.
"""

import os
import json
import sqlite3
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from decomposer import ComponentPlan, Component

class AssetSearchResult:
    def __init__(self, found: bool, file_path: Optional[str] = None, object_name: Optional[str] = None, source: str = "none"):
        self.found = found
        self.file_path = file_path
        self.object_name = object_name
        self.source = source

    def to_dict(self) -> Dict[str, Any]:
        return {
            "found": self.found,
            "file_path": self.file_path,
            "object_name": self.object_name,
            "source": self.source
        }

class BaseAssetRetriever(ABC):
    @abstractmethod
    def search(self, query: str) -> AssetSearchResult:
        """Search for a 3D asset using a text query."""
        pass

class LocalLibraryRetriever(BaseAssetRetriever):
    def __init__(self, index_path: str = "assets/library_index.json", db_path: str = "assets/library.db"):
        self.index_path = index_path
        self.db_path = db_path
        self.items: List[Dict[str, Any]] = []
        self._load_index()

    def _load_index(self):
        """Load index from JSON or SQLite DB."""
        if os.path.exists(self.index_path):
            try:
                with open(self.index_path, "r", encoding="utf-8") as f:
                    self.items = json.load(f)
            except Exception as e:
                print(f"[Retriever Warning] Could not load JSON index {self.index_path}: {e}")

        if os.path.exists(self.db_path):
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT id, tags, file_path, object_name, description FROM assets")
                rows = cursor.fetchall()
                for row in rows:
                    self.items.append({
                        "id": row[0],
                        "tags": row[1].split(",") if isinstance(row[1], str) else row[1],
                        "file_path": row[2],
                        "object_name": row[3],
                        "description": row[4]
                    })
                conn.close()
            except Exception:
                pass

    def search(self, query: str) -> AssetSearchResult:
        if not query or not self.items:
            return AssetSearchResult(found=False)

        q_lower = query.lower()
        query_words = set(q_lower.split())

        best_match = None
        best_score = 0

        for item in self.items:
            tags = [t.lower() for t in item.get("tags", [])]
            desc = item.get("description", "").lower()
            name = item.get("id", "").lower()

            score = 0
            for w in query_words:
                if any(w in tag for tag in tags):
                    score += 3
                if w in desc:
                    score += 2
                if w in name:
                    score += 1

            if score > best_score:
                best_score = score
                best_match = item

        if best_match and best_score >= 2:
            file_path = os.path.abspath(best_match["file_path"])
            return AssetSearchResult(
                found=True,
                file_path=file_path,
                object_name=best_match.get("object_name"),
                source="local"
            )

        return AssetSearchResult(found=False)

class ExternalApiRetriever(BaseAssetRetriever):
    """Stub/Interface adapter for external 3D APIs (BlenderKit / Poly Pizza)."""
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    def search(self, query: str) -> AssetSearchResult:
        # Stub implementation: Simulated external API response for standard queries
        if not query:
            return AssetSearchResult(found=False)
        
        # In a real integration, this makes HTTP requests to BlenderKit/PolyPizza endpoints
        return AssetSearchResult(found=False, source="external")

class AssetRetrieverRouter:
    """Routes component plan queries across asset retrievers and applies procedural fallbacks."""
    def __init__(self, local_retriever: Optional[LocalLibraryRetriever] = None, external_retriever: Optional[ExternalApiRetriever] = None):
        self.local_retriever = local_retriever or LocalLibraryRetriever()
        self.external_retriever = external_retriever or ExternalApiRetriever()

    def resolve_plan(self, plan: ComponentPlan) -> ComponentPlan:
        """Processes each component in ComponentPlan, resolves assets, or applies procedural fallbacks."""
        for comp in plan.components:
            if comp.type == "retrieved_asset":
                query = comp.suggested_query or comp.name
                
                # 1. Search local library
                res = self.local_retriever.search(query)
                
                # 2. Search external API if not found locally
                if not res.found:
                    res = self.external_retriever.search(query)

                # 3. Check if returned file exists on disk
                if res.found and res.file_path and os.path.exists(res.file_path):
                    print(f"[AssetRouter] Resolved asset for '{comp.name}': {res.file_path} (Object: {res.object_name})")
                    # Store resolved metadata in comp
                    comp.suggested_query = json.dumps({
                        "file_path": res.file_path,
                        "object_name": res.object_name
                    })
                else:
                    # 4. Fallback Rule: Switch to procedural primitive if asset is unavailable
                    print(f"[AssetRouter Fallback] Asset for query '{query}' not found. Falling back component '{comp.name}' to procedural primitive.")
                    comp.type = "procedural_primitive"
                    if not comp.primitive_type:
                        comp.primitive_type = "SPHERE" if "head" in comp.name.lower() or "eye" in comp.name.lower() else "CUBE"

        return plan
