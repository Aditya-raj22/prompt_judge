"""Clustering similar tips into groups."""

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict
import config
from src.logger import get_logger

logger = get_logger(__name__)


class TipClusterer:
    """Groups similar tips into clusters using embeddings."""

    def cluster_tips(self, db) -> Dict[str, any]:
        """
        Cluster unique tips based on semantic similarity.

        Args:
            db: Database instance

        Returns:
            Dict with clustering statistics
        """
        logger.info("Starting clustering process")
        print("\n=== Starting Clustering ===")

        # Get unique tips only
        tips = db.get_all_tips(exclude_duplicates=True)
        logger.info(f"Clustering {len(tips)} unique tips")
        print(f"Clustering {len(tips)} unique tips...")

        if len(tips) < config.MIN_CLUSTER_SIZE:
            logger.warning(f"Not enough tips to cluster (need at least {config.MIN_CLUSTER_SIZE})")
            print("Not enough tips to cluster")
            return {"clusters_created": 0, "tips_clustered": 0}

        # Get all embeddings
        embeddings = []
        tip_ids = []

        for tip in tips:
            embedding = db.get_embedding(tip['id'])
            if embedding:
                embeddings.append(embedding)
                tip_ids.append(tip['id'])

        if len(embeddings) < config.MIN_CLUSTER_SIZE:
            logger.warning(f"Not enough embeddings available (have {len(embeddings)}, need {config.MIN_CLUSTER_SIZE})")
            print("Not enough embeddings available")
            return {"clusters_created": 0, "tips_clustered": 0}

        logger.info(f"Using {len(embeddings)} embeddings for clustering")
        print(f"Using {len(embeddings)} embeddings for clustering...")

        # Convert to numpy array
        embedding_matrix = np.array(embeddings)

        # Perform agglomerative clustering
        # Using 1 - cosine similarity as distance metric
        # More granular: aim for 5-7 tips per cluster
        n_clusters = max(config.MIN_CLUSTER_SIZE, len(embeddings) // 6)  # ~6 tips per cluster
        n_clusters = min(n_clusters, len(embeddings) // config.MIN_CLUSTER_SIZE)

        # Ensure reasonable number of clusters (at least 5 if we have enough tips)
        if len(embeddings) >= 30:
            n_clusters = max(n_clusters, 5)

        logger.info(f"Creating {n_clusters} clusters using agglomerative clustering (more granular)")

        clustering = AgglomerativeClustering(
            n_clusters=n_clusters,
            metric='cosine',
            linkage='average'
        )

        labels = clustering.fit_predict(embedding_matrix)
        logger.debug(f"Clustering complete, generated {len(np.unique(labels))} cluster labels")

        # Create clusters in database
        cluster_map = {}  # label -> cluster_id

        for label in np.unique(labels):
            # Get tips in this cluster
            cluster_tip_indices = np.where(labels == label)[0]
            cluster_tip_ids = [tip_ids[i] for i in cluster_tip_indices]

            if len(cluster_tip_ids) < config.MIN_CLUSTER_SIZE:
                # Skip small clusters
                continue

            # Find representative tip (most central in the cluster)
            cluster_embeddings = embedding_matrix[cluster_tip_indices]
            centroid = np.mean(cluster_embeddings, axis=0)
            similarities = cosine_similarity([centroid], cluster_embeddings)[0]
            representative_idx = cluster_tip_indices[np.argmax(similarities)]
            representative_tip_id = tip_ids[representative_idx]

            # Get representative tip text for naming
            representative_tip = next(t for t in tips if t['id'] == representative_tip_id)

            # Create cluster name from representative tip
            cluster_name = self._generate_cluster_name(
                representative_tip['normalized_form'],
                representative_tip.get('category', 'general')
            )

            # Insert cluster
            cluster_id = db.insert_cluster(
                name=cluster_name,
                description=f"Cluster with {len(cluster_tip_ids)} similar tips",
                representative_tip_id=representative_tip_id,
                size=len(cluster_tip_ids)
            )

            cluster_map[label] = cluster_id

            # Assign tips to cluster
            for tip_id in cluster_tip_ids:
                db.update_tip_cluster(tip_id, cluster_id)

        stats = {
            "clusters_created": len(cluster_map),
            "tips_clustered": sum(1 for l in labels if l in cluster_map)
        }

        print(f"Created {stats['clusters_created']} clusters")
        print(f"Clustered {stats['tips_clustered']} tips")

        return stats

    def _generate_cluster_name(self, representative_text: str, category: str) -> str:
        """Generate a readable cluster name."""
        # Take first few words of representative tip
        words = representative_text.split()[:4]
        short_desc = ' '.join(words)

        # Add category
        if len(short_desc) > 40:
            short_desc = short_desc[:40] + '...'

        return f"{category}: {short_desc}"
