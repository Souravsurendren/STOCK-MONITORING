"""
RAG (Retrieval-Augmented Generation) Module - Vector embeddings and semantic search.
Chunks news articles, computes embeddings with SentenceTransformers, and stores in FAISS.
"""

from __future__ import annotations  # Enable string annotations

import pickle
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, TYPE_CHECKING

# Type checking imports - only used for type hints, not runtime
if TYPE_CHECKING:
    import numpy as np
    from numpy import ndarray as NDArray

try:
    import numpy as np
except ImportError:
    np = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

try:
    import faiss
except ImportError:
    faiss = None

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from config import (
    EMBEDDING_MODEL, 
    CHUNK_SIZE, 
    CHUNK_OVERLAP, 
    TOP_K_RETRIEVAL,
    EMBEDDINGS_DIR
)
from utils import DatabaseManager, setup_logging


class TextChunker:
    """
    Chunks text into overlapping segments for embedding.
    """
    
    def __init__(
        self, 
        chunk_size: int = CHUNK_SIZE, 
        chunk_overlap: int = CHUNK_OVERLAP
    ):
        """
        Initialize the text chunker.
        
        Args:
            chunk_size: Maximum characters per chunk
            chunk_overlap: Overlap between consecutive chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text to chunk
            
        Returns:
            List of text chunks
        """
        if not text or len(text) <= self.chunk_size:
            return [text] if text else []
        
        chunks = []
        start = 0
        
        while start < len(text):
            # Find end of chunk
            end = start + self.chunk_size
            
            if end >= len(text):
                # Last chunk
                chunks.append(text[start:].strip())
                break
            
            # Try to break at sentence boundary
            break_point = self._find_break_point(text, start, end)
            chunks.append(text[start:break_point].strip())
            
            # Move start with overlap
            start = break_point - self.chunk_overlap
            if start < 0:
                start = 0
        
        return [c for c in chunks if c]  # Remove empty chunks
    
    def _find_break_point(self, text: str, start: int, end: int) -> int:
        """
        Find best break point near end position.
        Prefers sentence boundaries (., !, ?) then word boundaries.
        """
        # Look for sentence end within last 20% of chunk
        search_start = end - int(self.chunk_size * 0.2)
        
        for i in range(end, search_start, -1):
            if i < len(text) and text[i] in '.!?\n':
                return i + 1
        
        # Fall back to word boundary
        for i in range(end, search_start, -1):
            if i < len(text) and text[i] == ' ':
                return i + 1
        
        return end
    
    def chunk_article(self, article: Dict) -> List[Dict]:
        """
        Chunk a news article with metadata.
        
        Args:
            article: Article dictionary with title, content/summary
            
        Returns:
            List of chunk dictionaries
        """
        # Combine title and content
        title = article.get('title', '')
        content = article.get('content') or article.get('summary', '')
        full_text = f"{title}\n\n{content}".strip()
        
        chunks = self.chunk_text(full_text)
        
        chunk_dicts = []
        for i, chunk_text in enumerate(chunks):
            chunk_dicts.append({
                'article_id': article.get('id'),
                'chunk_index': i,
                'chunk_text': chunk_text,
                'title': title,
                'source': article.get('source'),
                'published_date': article.get('published_date'),
                'companies': article.get('companies', []),
                'sectors': article.get('sectors', []),
                'sentiment_score': article.get('sentiment_score'),
                'sentiment_label': article.get('sentiment_label')
            })
        
        return chunk_dicts


class EmbeddingManager:
    """
    Manages text embeddings using SentenceTransformers.
    """
    
    def __init__(self, model_name: str = EMBEDDING_MODEL):
        """
        Initialize embedding manager.
        
        Args:
            model_name: SentenceTransformer model name
        """
        if SentenceTransformer is None:
            raise ImportError("sentence-transformers is required. Install with: pip install sentence-transformers")
        if np is None:
            raise ImportError("numpy is required. Install with: pip install numpy")
        
        self.model_name = model_name
        self._model = None
        self.embedding_dim = None
        
        logger.info(f"EmbeddingManager initialized with model: {model_name}")
    
    @property
    def model(self) -> Any:
        """Lazy load the embedding model."""
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            self.embedding_dim = self._model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded. Embedding dimension: {self.embedding_dim}")
        return self._model
    
    def embed_text(self, text: str) -> Any:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as numpy array
        """
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding
    
    def embed_texts(self, texts: List[str], batch_size: int = 32) -> Any:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            batch_size: Batch size for encoding
            
        Returns:
            2D numpy array of embeddings
        """
        if not texts:
            return np.array([])
        
        logger.info(f"Embedding {len(texts)} texts...")
        embeddings = self.model.encode(
            texts, 
            batch_size=batch_size,
            convert_to_numpy=True,
            show_progress_bar=len(texts) > 100
        )
        
        return embeddings
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings."""
        return self.model.get_sentence_embedding_dimension()


class FAISSIndex:
    """
    FAISS vector index for similarity search.
    Supports persistence and incremental updates.
    """
    
    def __init__(
        self, 
        embedding_dim: int,
        index_path: Optional[Path] = None
    ):
        """
        Initialize FAISS index.
        
        Args:
            embedding_dim: Dimension of embedding vectors
            index_path: Path to save/load index
        """
        if faiss is None:
            raise ImportError("faiss-cpu is required. Install with: pip install faiss-cpu")
        
        self.embedding_dim = embedding_dim
        self.index_path = index_path or EMBEDDINGS_DIR / "faiss_index.bin"
        self.metadata_path = self.index_path.with_suffix('.pkl')
        
        # Initialize or load index
        self.index = None
        self.metadata: List[Dict] = []  # Store chunk metadata
        
        self._init_or_load_index()
    
    def _init_or_load_index(self) -> None:
        """Initialize new index or load existing one."""
        if self.index_path.exists():
            self.load()
        else:
            # Create new index (L2 distance)
            self.index = faiss.IndexFlatL2(self.embedding_dim)
            logger.info(f"Created new FAISS index with dimension {self.embedding_dim}")
    
    def add_embeddings(
        self, 
        embeddings: Any, 
        metadata: List[Dict]
    ) -> List[int]:
        """
        Add embeddings to the index.
        
        Args:
            embeddings: 2D numpy array of embeddings
            metadata: List of metadata dicts for each embedding
            
        Returns:
            List of assigned indices
        """
        if len(embeddings) != len(metadata):
            raise ValueError("Embeddings and metadata count mismatch")
        
        # Get starting index
        start_idx = self.index.ntotal
        
        # Add to FAISS
        self.index.add(embeddings.astype(np.float32))
        
        # Store metadata
        indices = []
        for i, meta in enumerate(metadata):
            meta['faiss_index'] = start_idx + i
            self.metadata.append(meta)
            indices.append(start_idx + i)
        
        logger.info(f"Added {len(embeddings)} embeddings. Total: {self.index.ntotal}")
        
        return indices
    
    def search(
        self, 
        query_embedding: Any, 
        top_k: int = TOP_K_RETRIEVAL
    ) -> List[Tuple[int, float, Dict]]:
        """
        Search for similar embeddings.
        
        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            
        Returns:
            List of (index, distance, metadata) tuples
        """
        if self.index.ntotal == 0:
            return []
        
        # Ensure correct shape
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        
        # Search
        distances, indices = self.index.search(
            query_embedding.astype(np.float32), 
            min(top_k, self.index.ntotal)
        )
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx >= 0 and idx < len(self.metadata):
                results.append((int(idx), float(dist), self.metadata[idx]))
        
        return results
    
    def search_multiple(
        self, 
        query_embeddings: Any, 
        top_k: int = TOP_K_RETRIEVAL
    ) -> List[List[Tuple[int, float, Dict]]]:
        """
        Search for multiple queries.
        
        Args:
            query_embeddings: 2D array of query vectors
            top_k: Number of results per query
            
        Returns:
            List of result lists
        """
        if self.index.ntotal == 0:
            return [[] for _ in range(len(query_embeddings))]
        
        distances, indices = self.index.search(
            query_embeddings.astype(np.float32),
            min(top_k, self.index.ntotal)
        )
        
        all_results = []
        for query_dists, query_idxs in zip(distances, indices):
            results = []
            for dist, idx in zip(query_dists, query_idxs):
                if idx >= 0 and idx < len(self.metadata):
                    results.append((int(idx), float(dist), self.metadata[idx]))
            all_results.append(results)
        
        return all_results
    
    def save(self) -> None:
        """Save index and metadata to disk."""
        # Save FAISS index
        faiss.write_index(self.index, str(self.index_path))
        
        # Save metadata
        with open(self.metadata_path, 'wb') as f:
            pickle.dump(self.metadata, f)
        
        logger.info(f"Saved FAISS index ({self.index.ntotal} vectors) to {self.index_path}")
    
    def load(self) -> None:
        """Load index and metadata from disk."""
        try:
            self.index = faiss.read_index(str(self.index_path))
            
            with open(self.metadata_path, 'rb') as f:
                self.metadata = pickle.load(f)
            
            logger.info(f"Loaded FAISS index ({self.index.ntotal} vectors) from {self.index_path}")
            
        except Exception as e:
            logger.warning(f"Error loading index: {e}. Creating new index.")
            self.index = faiss.IndexFlatL2(self.embedding_dim)
            self.metadata = []
    
    def clear(self) -> None:
        """Clear the index."""
        self.index = faiss.IndexFlatL2(self.embedding_dim)
        self.metadata = []
        logger.info("FAISS index cleared")
    
    @property
    def size(self) -> int:
        """Get number of vectors in index."""
        return self.index.ntotal


class NewsRAG:
    """
    Complete RAG system for news retrieval.
    Combines chunking, embedding, and FAISS indexing.
    """
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize the News RAG system.
        
        Args:
            db_manager: Optional DatabaseManager instance
        """
        self.db = db_manager or DatabaseManager()
        self.chunker = TextChunker()
        self.embedder = EmbeddingManager()
        
        # Initialize FAISS index
        embedding_dim = self.embedder.get_embedding_dimension()
        self.index = FAISSIndex(embedding_dim)
        
        logger.info("NewsRAG system initialized")
    
    def process_article(self, article: Dict) -> int:
        """
        Process a single article: chunk, embed, and index.
        
        Args:
            article: Article dictionary
            
        Returns:
            Number of chunks indexed
        """
        # Chunk article
        chunks = self.chunker.chunk_article(article)
        
        if not chunks:
            return 0
        
        # Get embeddings
        chunk_texts = [c['chunk_text'] for c in chunks]
        embeddings = self.embedder.embed_texts(chunk_texts)
        
        # Add to index
        indices = self.index.add_embeddings(embeddings, chunks)
        
        # Store metadata in database
        for chunk, idx in zip(chunks, indices):
            self.db.insert_embedding_metadata(
                news_id=chunk.get('article_id'),
                chunk_index=chunk['chunk_index'],
                chunk_text=chunk['chunk_text'],
                faiss_index=idx
            )
        
        return len(chunks)
    
    def process_articles(self, articles: List[Dict]) -> int:
        """
        Process multiple articles.
        
        Args:
            articles: List of article dictionaries
            
        Returns:
            Total chunks indexed
        """
        total_chunks = 0
        
        for article in articles:
            try:
                chunks = self.process_article(article)
                total_chunks += chunks
                
                # Mark as processed
                if article.get('id'):
                    self.db.mark_article_processed(article['id'])
                    
            except Exception as e:
                logger.error(f"Error processing article {article.get('id')}: {e}")
        
        # Save index
        self.index.save()
        
        logger.info(f"Processed {len(articles)} articles, indexed {total_chunks} chunks")
        return total_chunks
    
    def process_unprocessed_articles(self) -> int:
        """
        Process all unprocessed articles from database.
        
        Returns:
            Number of chunks indexed
        """
        articles = self.db.get_unprocessed_articles(limit=500)
        
        if not articles:
            logger.info("No unprocessed articles found")
            return 0
        
        return self.process_articles(articles)
    
    def search(
        self, 
        query: str, 
        top_k: int = TOP_K_RETRIEVAL,
        filter_company: Optional[str] = None,
        filter_sector: Optional[str] = None
    ) -> List[Dict]:
        """
        Search for relevant news chunks.
        
        Args:
            query: Search query text
            top_k: Number of results to return
            filter_company: Optional company filter
            filter_sector: Optional sector filter
            
        Returns:
            List of relevant chunks with metadata
        """
        # Embed query
        query_embedding = self.embedder.embed_text(query)
        
        # Search with extra results for filtering
        search_k = top_k * 3 if (filter_company or filter_sector) else top_k
        results = self.index.search(query_embedding, search_k)
        
        # Filter and format results
        formatted_results = []
        
        for idx, distance, metadata in results:
            # Apply filters
            if filter_company:
                companies = metadata.get('companies', [])
                if not any(filter_company.lower() in c.lower() for c in companies):
                    continue
            
            if filter_sector:
                sectors = metadata.get('sectors', [])
                if filter_sector not in sectors:
                    continue
            
            # Calculate similarity score (convert L2 distance to similarity)
            similarity = 1 / (1 + distance)
            
            formatted_results.append({
                'chunk_text': metadata.get('chunk_text', ''),
                'title': metadata.get('title', ''),
                'source': metadata.get('source', ''),
                'published_date': metadata.get('published_date'),
                'companies': metadata.get('companies', []),
                'sectors': metadata.get('sectors', []),
                'sentiment_score': metadata.get('sentiment_score'),
                'sentiment_label': metadata.get('sentiment_label'),
                'similarity_score': round(similarity, 4),
                'faiss_index': idx
            })
            
            if len(formatted_results) >= top_k:
                break
        
        return formatted_results
    
    def search_by_company(self, company: str, top_k: int = 10) -> List[Dict]:
        """
        Search for news related to a specific company.
        
        Args:
            company: Company name
            top_k: Number of results
            
        Returns:
            List of relevant news chunks
        """
        query = f"Latest news and updates about {company}"
        return self.search(query, top_k=top_k, filter_company=company)
    
    def search_by_topic(
        self, 
        topic: str, 
        top_k: int = 10
    ) -> List[Dict]:
        """
        Search for news by topic.
        
        Args:
            topic: Topic to search (e.g., 'earnings', 'dividend', 'acquisition')
            top_k: Number of results
            
        Returns:
            List of relevant news chunks
        """
        return self.search(topic, top_k=top_k)
    
    def get_related_news(
        self, 
        text: str, 
        top_k: int = 5
    ) -> List[Dict]:
        """
        Find news related to given text/context.
        
        Args:
            text: Reference text to find related news
            top_k: Number of results
            
        Returns:
            List of related news chunks
        """
        return self.search(text, top_k=top_k)
    
    def get_context_for_query(
        self, 
        query: str, 
        max_chunks: int = 5,
        max_chars: int = 2000
    ) -> str:
        """
        Get concatenated context for a query (for LLM prompting).
        
        Args:
            query: Search query
            max_chunks: Maximum chunks to include
            max_chars: Maximum total characters
            
        Returns:
            Concatenated context string
        """
        results = self.search(query, top_k=max_chunks)
        
        context_parts = []
        total_chars = 0
        
        for result in results:
            chunk = result['chunk_text']
            
            if total_chars + len(chunk) > max_chars:
                break
            
            context_parts.append(f"[{result['source']}] {chunk}")
            total_chars += len(chunk)
        
        return "\n\n".join(context_parts)
    
    def save_index(self) -> None:
        """Save the FAISS index to disk."""
        self.index.save()
    
    def get_stats(self) -> Dict:
        """Get RAG system statistics."""
        return {
            'index_size': self.index.size,
            'embedding_model': self.embedder.model_name,
            'embedding_dim': self.embedder.embedding_dim,
            'chunk_size': self.chunker.chunk_size,
            'chunk_overlap': self.chunker.chunk_overlap
        }


# =============================================================================
# Convenience Functions
# =============================================================================
def build_news_index() -> NewsRAG:
    """
    Build/update the news index from database.
    
    Returns:
        Initialized NewsRAG instance
    """
    rag = NewsRAG()
    rag.process_unprocessed_articles()
    return rag


def search_news(query: str, top_k: int = 5) -> List[Dict]:
    """
    Convenience function to search news.
    
    Args:
        query: Search query
        top_k: Number of results
        
    Returns:
        List of relevant news
    """
    rag = NewsRAG()
    return rag.search(query, top_k)


def main():
    """Main function to demonstrate RAG functionality."""
    logger.info("Starting RAG Module Demo")
    
    # Initialize RAG system
    rag = NewsRAG()
    
    # Sample articles for testing
    sample_articles = [
        {
            'id': 1,
            'title': 'TCS Q3 Results: Net profit rises 12% to Rs 11,735 crore',
            'content': '''Tata Consultancy Services reported strong third quarter results 
            with net profit rising 12% year-on-year to Rs 11,735 crore. Revenue grew 
            8% to Rs 59,162 crore driven by strong deal wins in digital transformation. 
            The IT major maintained its industry-leading margins and announced dividend 
            of Rs 75 per share. CEO commented that growth momentum continues across 
            all verticals and geographies.''',
            'source': 'Economic Times',
            'published_date': '2024-01-10',
            'companies': ['Tata Consultancy Services'],
            'sectors': ['IT'],
            'sentiment_score': 0.8,
            'sentiment_label': 'Very Positive'
        },
        {
            'id': 2,
            'title': 'Reliance Industries announces major expansion in green energy',
            'content': '''Reliance Industries unveiled ambitious plans for green energy 
            expansion with Rs 75,000 crore investment over next 3 years. The company 
            aims to become carbon neutral by 2035. New solar manufacturing facility 
            will create 10,000 jobs. Chairman highlighted the strategic shift towards 
            sustainable energy as key growth driver for the future.''',
            'source': 'Moneycontrol',
            'published_date': '2024-01-09',
            'companies': ['Reliance Industries'],
            'sectors': ['Oil & Gas'],
            'sentiment_score': 0.6,
            'sentiment_label': 'Positive'
        },
        {
            'id': 3,
            'title': 'HDFC Bank reports loan growth slowdown amid regulatory concerns',
            'content': '''HDFC Bank witnessed slower loan growth in the December quarter 
            amid regulatory scrutiny on digital practices. The bank's advances grew 
            15% compared to 20% in the previous quarter. Management assured that 
            compliance issues are being addressed. Analysts remain cautious about 
            near-term growth prospects while maintaining long-term positive outlook.''',
            'source': 'Business Standard',
            'published_date': '2024-01-11',
            'companies': ['HDFC Bank'],
            'sectors': ['Banking'],
            'sentiment_score': -0.2,
            'sentiment_label': 'Negative'
        }
    ]
    
    # Process sample articles
    logger.info("\n=== Processing Sample Articles ===")
    total_chunks = rag.process_articles(sample_articles)
    logger.info(f"Indexed {total_chunks} chunks from {len(sample_articles)} articles")
    
    # Test searches
    logger.info("\n=== Search Tests ===")
    
    # Search 1: Query about profits
    results = rag.search("quarterly profit results earnings", top_k=3)
    logger.info("\nSearch: 'quarterly profit results earnings'")
    for i, result in enumerate(results, 1):
        logger.info(f"  {i}. {result['title'][:50]}... (score: {result['similarity_score']:.4f})")
    
    # Search 2: Company-specific
    results = rag.search_by_company("TCS", top_k=3)
    logger.info("\nSearch by company: 'TCS'")
    for i, result in enumerate(results, 1):
        logger.info(f"  {i}. {result['title'][:50]}... (score: {result['similarity_score']:.4f})")
    
    # Search 3: Topic search
    results = rag.search_by_topic("green energy investment", top_k=3)
    logger.info("\nSearch by topic: 'green energy investment'")
    for i, result in enumerate(results, 1):
        logger.info(f"  {i}. {result['title'][:50]}... (score: {result['similarity_score']:.4f})")
    
    # Get context for a query
    logger.info("\n=== Context Generation ===")
    context = rag.get_context_for_query("What are the latest TCS results?", max_chunks=2)
    logger.info(f"Generated context ({len(context)} chars):\n{context[:500]}...")
    
    # Show stats
    stats = rag.get_stats()
    logger.info(f"\n=== RAG Stats ===")
    logger.info(f"Index size: {stats['index_size']} vectors")
    logger.info(f"Embedding model: {stats['embedding_model']}")
    logger.info(f"Embedding dimension: {stats['embedding_dim']}")
    
    logger.info("\nRAG Module Demo completed")


if __name__ == "__main__":
    main()
