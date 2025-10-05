"""
Knowledge Base for storing and retrieving research information
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
import numpy as np
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings

from .database import ResearchDatabase


class KnowledgeBase:
    """
    Knowledge base for storing and retrieving research information.
    Uses vector embeddings for semantic search.
    """
    
    def __init__(self, 
                 chroma_host: str = "localhost",
                 chroma_port: int = 8000,
                 model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the knowledge base.
        
        Args:
            chroma_host: ChromaDB host
            chroma_port: ChromaDB port
            model_name: Sentence transformer model name
        """
        self.model_name = model_name
        self.embedding_model = SentenceTransformer(model_name)
        
        # Initialize ChromaDB client
        self.chroma_client = chromadb.Client(Settings(
            chroma_api_impl="rest",
            chroma_server_host=chroma_host,
            chroma_server_http_port=chroma_port
        ))
        
        # Get or create collection
        try:
            self.collection = self.chroma_client.get_collection("research_knowledge")
        except:
            self.collection = self.chroma_client.create_collection(
                name="research_knowledge",
                metadata={"description": "Research knowledge base"}
            )
    
    async def store_research(self, research_data: Dict[str, Any]) -> str:
        """
        Store research data in the knowledge base.
        
        Args:
            research_data: Dictionary containing research information
            
        Returns:
            Storage ID
        """
        try:
            # Extract key information
            content = research_data.get("content", "")
            topic = research_data.get("topic", "general")
            source = research_data.get("source", "unknown")
            metadata = research_data.get("metadata", {})
            
            # Generate embedding
            embedding = self.embedding_model.encode(content).tolist()
            
            # Store in ChromaDB
            storage_id = f"{topic}_{datetime.now().timestamp()}"
            
            self.collection.add(
                ids=[storage_id],
                embeddings=[embedding],
                documents=[content],
                metadatas=[{
                    "topic": topic,
                    "source": source,
                    "timestamp": datetime.now().isoformat(),
                    **metadata
                }]
            )
            
            return storage_id
            
        except Exception as e:
            print(f"Error storing research: {e}")
            return None
    
    async def search(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search the knowledge base using semantic similarity.
        
        Args:
            query: Search query
            n_results: Number of results to return
            
        Returns:
            List of relevant knowledge entries
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode(query).tolist()
            
            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            
            # Format results
            formatted_results = []
            for i, (doc, metadata, distance) in enumerate(zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            )):
                formatted_results.append({
                    "content": doc,
                    "metadata": metadata,
                    "similarity_score": 1 - distance,  # Convert distance to similarity
                    "rank": i + 1
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"Error searching knowledge base: {e}")
            return []
    
    async def get_related_topics(self, topic: str, n_topics: int = 5) -> List[str]:
        """
        Get related topics based on semantic similarity.
        
        Args:
            topic: Base topic
            n_topics: Number of related topics to return
            
        Returns:
            List of related topics
        """
        try:
            # Search for similar content
            results = await self.search(topic, n_results=n_topics)
            
            # Extract unique topics
            topics = set()
            for result in results:
                if "topic" in result["metadata"]:
                    topics.add(result["metadata"]["topic"])
            
            return list(topics)
            
        except Exception as e:
            print(f"Error getting related topics: {e}")
            return []
    
    async def get_knowledge_summary(self, topic: str) -> Dict[str, Any]:
        """
        Get a summary of knowledge for a specific topic.
        
        Args:
            topic: Topic to summarize
            
        Returns:
            Dictionary containing knowledge summary
        """
        try:
            # Search for relevant information
            results = await self.search(topic, n_results=10)
            
            if not results:
                return {
                    "topic": topic,
                    "summary": "No knowledge found for this topic.",
                    "confidence": 0.0,
                    "sources": []
                }
            
            # Extract key information
            sources = [r["metadata"].get("source", "unknown") for r in results]
            avg_similarity = sum(r["similarity_score"] for r in results) / len(results)
            
            # Generate summary (in production, use LLM for this)
            summary = f"Found {len(results)} relevant entries for '{topic}' with average similarity of {avg_similarity:.2f}."
            
            return {
                "topic": topic,
                "summary": summary,
                "confidence": avg_similarity,
                "sources": list(set(sources)),
                "entry_count": len(results)
            }
            
        except Exception as e:
            print(f"Error generating knowledge summary: {e}")
            return {
                "topic": topic,
                "summary": f"Error generating summary: {str(e)}",
                "confidence": 0.0,
                "sources": []
            }
    
    async def update_knowledge(self, knowledge_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update existing knowledge entry.
        
        Args:
            knowledge_id: ID of the knowledge entry
            updates: Dictionary containing updates
            
        Returns:
            Success status
        """
        try:
            # Get existing entry
            existing = self.collection.get(ids=[knowledge_id])
            
            if not existing["ids"]:
                return False
            
            # Update metadata
            new_metadata = existing["metadatas"][0].copy()
            new_metadata.update(updates.get("metadata", {}))
            
            # Update in ChromaDB
            self.collection.update(
                ids=[knowledge_id],
                metadatas=[new_metadata]
            )
            
            return True
            
        except Exception as e:
            print(f"Error updating knowledge: {e}")
            return False
    
    async def delete_knowledge(self, knowledge_id: str) -> bool:
        """
        Delete a knowledge entry.
        
        Args:
            knowledge_id: ID of the knowledge entry to delete
            
        Returns:
            Success status
        """
        try:
            self.collection.delete(ids=[knowledge_id])
            return True
            
        except Exception as e:
            print(f"Error deleting knowledge: {e}")
            return False
    
    async def get_knowledge_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the knowledge base.
        
        Returns:
            Dictionary containing knowledge base statistics
        """
        try:
            # Get collection count
            count = self.collection.count()
            
            # Get sample of entries for analysis
            sample = self.collection.get(limit=100)
            
            # Analyze topics
            topics = {}
            for metadata in sample["metadatas"]:
                topic = metadata.get("topic", "unknown")
                topics[topic] = topics.get(topic, 0) + 1
            
            return {
                "total_entries": count,
                "top_topics": dict(sorted(topics.items(), key=lambda x: x[1], reverse=True)[:10]),
                "unique_topics": len(topics),
                "last_updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Error getting knowledge stats: {e}")
            return {
                "total_entries": 0,
                "top_topics": {},
                "unique_topics": 0,
                "last_updated": datetime.now().isoformat()
            }
