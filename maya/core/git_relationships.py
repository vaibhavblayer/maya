"""
Git-based relationship management for Maya problems.

This module provides utilities for tracking and managing parent-child relationships
between canonical problems, derived problems, and variants in Git repositories.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass
from datetime import datetime

from .git_integration import GitRepository, GitError
from .git_schemas import (
    ParentRelationshipMetadata,
    GitProblemSchema,
    RelationshipType,
    ProblemStatus,
    VariantStrategy
)
from .schemas import ProblemFormType

logger = logging.getLogger(__name__)


@dataclass
class ProblemRelationship:
    """Represents a relationship between two problems."""
    parent_id: str
    child_id: str
    relationship_type: RelationshipType
    derived_type: Optional[ProblemFormType] = None
    variant_strategy: Optional[VariantStrategy] = None
    variant_number: Optional[int] = None
    status: ProblemStatus = ProblemStatus.DRAFT
    created_at: Optional[datetime] = None


@dataclass
class RelationshipNode:
    """Represents a node in the relationship graph."""
    problem_id: str
    problem_type: str  # canonical, derived, variant
    parent_id: Optional[str] = None
    children: List[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.children is None:
            self.children = []


class GitRelationshipTracker:
    """
    Tracks parent-child relationships between problems in Git repositories.
    
    This class provides functionality to:
    - Track relationships through directory structure and metadata files
    - Build relationship graphs from Git repository contents
    - Validate relationship consistency
    - Query relationships efficiently
    """
    
    def __init__(self, git_repo: GitRepository):
        """
        Initialize relationship tracker.
        
        Args:
            git_repo: GitRepository instance for the target repository
        """
        self.git_repo = git_repo
        self.repo_root = git_repo.path
        self._relationship_cache: Optional[Dict[str, RelationshipNode]] = None
        self._last_cache_update: Optional[datetime] = None
    
    def track_parent_child_relationship(
        self,
        parent_id: str,
        child_id: str,
        relationship_type: RelationshipType,
        derived_type: Optional[ProblemFormType] = None,
        variant_strategy: Optional[VariantStrategy] = None,
        variant_number: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ProblemRelationship:
        """
        Track a new parent-child relationship.
        
        Args:
            parent_id: ID of the parent problem
            child_id: ID of the child problem
            relationship_type: Type of relationship (derived or variant)
            derived_type: Type of derived problem (if applicable)
            variant_strategy: Strategy used for variant (if applicable)
            variant_number: Variant sequence number (if applicable)
            metadata: Additional metadata for the relationship
            
        Returns:
            ProblemRelationship object representing the tracked relationship
            
        Raises:
            GitError: If Git operations fail
            ValueError: If relationship parameters are invalid
        """
        logger.info(f"Tracking relationship: {parent_id} -> {child_id} ({relationship_type.value})")
        
        # Validate relationship parameters
        if relationship_type == RelationshipType.DERIVED and not derived_type:
            raise ValueError("derived_type must be provided for derived relationships")
        
        if relationship_type == RelationshipType.VARIANT and not variant_strategy:
            raise ValueError("variant_strategy must be provided for variant relationships")
        
        # Verify parent exists
        if not self._problem_exists(parent_id):
            raise ValueError(f"Parent problem does not exist: {parent_id}")
        
        # Create relationship object
        relationship = ProblemRelationship(
            parent_id=parent_id,
            child_id=child_id,
            relationship_type=relationship_type,
            derived_type=derived_type,
            variant_strategy=variant_strategy,
            variant_number=variant_number,
            created_at=datetime.utcnow()
        )
        
        # Update parent.yaml file for the child problem
        self._update_parent_metadata_file(child_id, relationship, metadata)
        
        # Invalidate cache
        self._invalidate_cache()
        
        logger.info(f"Successfully tracked relationship: {parent_id} -> {child_id}")
        return relationship
    
    def get_children(self, parent_id: str) -> List[ProblemRelationship]:
        """
        Get all children of a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            
        Returns:
            List of ProblemRelationship objects for all children
        """
        logger.debug(f"Getting children for parent: {parent_id}")
        
        relationships = []
        
        # Check derived problems
        derived_dir = self.repo_root / "derived"
        if derived_dir.exists():
            for child_dir in derived_dir.iterdir():
                if not child_dir.is_dir():
                    continue
                
                # Check if this is a child of the specified parent
                if child_dir.name.startswith(f"{parent_id}_"):
                    relationship = self._load_relationship_from_directory(child_dir)
                    if relationship and relationship.parent_id == parent_id:
                        relationships.append(relationship)
        
        # Check variant problems
        variants_dir = self.repo_root / "variants"
        if variants_dir.exists():
            for child_dir in variants_dir.iterdir():
                if not child_dir.is_dir():
                    continue
                
                # Check if this is a variant of the specified parent
                if child_dir.name.startswith(f"{parent_id}_var_"):
                    relationship = self._load_relationship_from_directory(child_dir)
                    if relationship and relationship.parent_id == parent_id:
                        relationships.append(relationship)
        
        logger.debug(f"Found {len(relationships)} children for parent: {parent_id}")
        return relationships
    
    def get_parent(self, child_id: str) -> Optional[ProblemRelationship]:
        """
        Get the parent of a child problem.
        
        Args:
            child_id: ID of the child problem
            
        Returns:
            ProblemRelationship object for the parent, or None if no parent
        """
        logger.debug(f"Getting parent for child: {child_id}")
        
        # Find the child problem directory
        child_dir = self._find_problem_directory(child_id)
        if not child_dir:
            logger.warning(f"Child problem directory not found: {child_id}")
            return None
        
        # Load relationship from directory
        relationship = self._load_relationship_from_directory(child_dir)
        if relationship:
            logger.debug(f"Found parent {relationship.parent_id} for child: {child_id}")
        else:
            logger.debug(f"No parent found for child: {child_id}")
        
        return relationship
    
    def get_ancestors(self, problem_id: str) -> List[str]:
        """
        Get all ancestors of a problem (parent, grandparent, etc.).
        
        Args:
            problem_id: ID of the problem
            
        Returns:
            List of ancestor problem IDs, ordered from immediate parent to root
        """
        logger.debug(f"Getting ancestors for problem: {problem_id}")
        
        ancestors = []
        current_id = problem_id
        visited = set()  # Prevent infinite loops
        
        while current_id and current_id not in visited:
            visited.add(current_id)
            parent_relationship = self.get_parent(current_id)
            
            if parent_relationship:
                ancestors.append(parent_relationship.parent_id)
                current_id = parent_relationship.parent_id
            else:
                break
        
        logger.debug(f"Found {len(ancestors)} ancestors for problem: {problem_id}")
        return ancestors
    
    def get_descendants(self, problem_id: str) -> List[str]:
        """
        Get all descendants of a problem (children, grandchildren, etc.).
        
        Args:
            problem_id: ID of the problem
            
        Returns:
            List of descendant problem IDs
        """
        logger.debug(f"Getting descendants for problem: {problem_id}")
        
        descendants = []
        visited = set()  # Prevent infinite loops
        to_visit = [problem_id]
        
        while to_visit:
            current_id = to_visit.pop(0)
            if current_id in visited:
                continue
            
            visited.add(current_id)
            children = self.get_children(current_id)
            
            for child_relationship in children:
                child_id = child_relationship.child_id
                if child_id not in visited:
                    descendants.append(child_id)
                    to_visit.append(child_id)
        
        logger.debug(f"Found {len(descendants)} descendants for problem: {problem_id}")
        return descendants
    
    def get_siblings(self, problem_id: str) -> List[str]:
        """
        Get all siblings of a problem (problems with the same parent).
        
        Args:
            problem_id: ID of the problem
            
        Returns:
            List of sibling problem IDs (excluding the problem itself)
        """
        logger.debug(f"Getting siblings for problem: {problem_id}")
        
        parent_relationship = self.get_parent(problem_id)
        if not parent_relationship:
            logger.debug(f"No parent found for problem: {problem_id}")
            return []
        
        # Get all children of the parent
        siblings = []
        children = self.get_children(parent_relationship.parent_id)
        
        for child_relationship in children:
            if child_relationship.child_id != problem_id:
                siblings.append(child_relationship.child_id)
        
        logger.debug(f"Found {len(siblings)} siblings for problem: {problem_id}")
        return siblings
    
    def update_relationship_status(
        self,
        child_id: str,
        new_status: ProblemStatus,
        review_notes: Optional[str] = None
    ) -> bool:
        """
        Update the status of a relationship.
        
        Args:
            child_id: ID of the child problem
            new_status: New status to set
            review_notes: Optional review notes
            
        Returns:
            True if update was successful, False otherwise
        """
        logger.info(f"Updating relationship status for {child_id} to {new_status.value}")
        
        # Find the child problem directory
        child_dir = self._find_problem_directory(child_id)
        if not child_dir:
            logger.error(f"Child problem directory not found: {child_id}")
            return False
        
        # Load existing parent metadata
        parent_file = child_dir / "parent.yaml"
        if not parent_file.exists():
            logger.error(f"Parent metadata file not found: {parent_file}")
            return False
        
        try:
            with open(parent_file, 'r', encoding='utf-8') as f:
                parent_metadata = GitProblemSchema.deserialize_parent_metadata(f.read())
            
            # Update status and review notes
            parent_metadata.status = new_status
            if review_notes:
                parent_metadata.review_notes = review_notes
            
            # Write back to file
            with open(parent_file, 'w', encoding='utf-8') as f:
                f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
            
            # Invalidate cache
            self._invalidate_cache()
            
            logger.info(f"Successfully updated relationship status for {child_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating relationship status for {child_id}: {e}")
            return False
    
    def remove_relationship(self, child_id: str) -> bool:
        """
        Remove a parent-child relationship.
        
        Args:
            child_id: ID of the child problem
            
        Returns:
            True if removal was successful, False otherwise
        """
        logger.info(f"Removing relationship for child: {child_id}")
        
        # Find the child problem directory
        child_dir = self._find_problem_directory(child_id)
        if not child_dir:
            logger.error(f"Child problem directory not found: {child_id}")
            return False
        
        # Remove parent.yaml file
        parent_file = child_dir / "parent.yaml"
        if parent_file.exists():
            try:
                parent_file.unlink()
                logger.info(f"Removed parent metadata file: {parent_file}")
                
                # Invalidate cache
                self._invalidate_cache()
                return True
                
            except Exception as e:
                logger.error(f"Error removing parent metadata file: {e}")
                return False
        else:
            logger.warning(f"Parent metadata file not found: {parent_file}")
            return False
    
    def _problem_exists(self, problem_id: str) -> bool:
        """Check if a problem exists in the repository."""
        return self._find_problem_directory(problem_id) is not None
    
    def _find_problem_directory(self, problem_id: str) -> Optional[Path]:
        """Find the directory containing a problem."""
        # Check canonical problems
        canonical_dir = self.repo_root / "canonical" / problem_id
        if canonical_dir.exists():
            return canonical_dir
        
        # Check derived problems
        derived_dir = self.repo_root / "derived"
        if derived_dir.exists():
            for child_dir in derived_dir.iterdir():
                if child_dir.is_dir() and child_dir.name == problem_id:
                    return child_dir
        
        # Check variant problems
        variants_dir = self.repo_root / "variants"
        if variants_dir.exists():
            for child_dir in variants_dir.iterdir():
                if child_dir.is_dir() and child_dir.name == problem_id:
                    return child_dir
        
        return None
    
    def _load_relationship_from_directory(self, problem_dir: Path) -> Optional[ProblemRelationship]:
        """Load relationship information from a problem directory."""
        parent_file = problem_dir / "parent.yaml"
        if not parent_file.exists():
            return None
        
        try:
            with open(parent_file, 'r', encoding='utf-8') as f:
                parent_metadata = GitProblemSchema.deserialize_parent_metadata(f.read())
            
            return ProblemRelationship(
                parent_id=parent_metadata.parent_id,
                child_id=problem_dir.name,
                relationship_type=parent_metadata.relationship_type,
                derived_type=parent_metadata.derived_type,
                variant_strategy=parent_metadata.variant_strategy,
                variant_number=parent_metadata.variant_number,
                status=parent_metadata.status,
                created_at=parent_metadata.generation_timestamp
            )
            
        except Exception as e:
            logger.error(f"Error loading relationship from {problem_dir}: {e}")
            return None
    
    def _update_parent_metadata_file(
        self,
        child_id: str,
        relationship: ProblemRelationship,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Update the parent.yaml file for a child problem."""
        child_dir = self._find_problem_directory(child_id)
        if not child_dir:
            raise ValueError(f"Child problem directory not found: {child_id}")
        
        # Create parent metadata
        parent_metadata = ParentRelationshipMetadata(
            parent_id=relationship.parent_id,
            relationship_type=relationship.relationship_type,
            derived_type=relationship.derived_type,
            variant_strategy=relationship.variant_strategy,
            variant_number=relationship.variant_number,
            generation_timestamp=relationship.created_at or datetime.utcnow(),
            status=relationship.status
        )
        
        # Add additional metadata if provided
        if metadata:
            if 'generation_model' in metadata:
                parent_metadata.generation_model = metadata['generation_model']
            if 'generation_prompt_version' in metadata:
                parent_metadata.generation_prompt_version = metadata['generation_prompt_version']
            if 'review_notes' in metadata:
                parent_metadata.review_notes = metadata['review_notes']
        
        # Write parent.yaml file
        parent_file = child_dir / "parent.yaml"
        with open(parent_file, 'w', encoding='utf-8') as f:
            f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
    
    def _invalidate_cache(self) -> None:
        """Invalidate the relationship cache."""
        self._relationship_cache = None
        self._last_cache_update = None


class GitRelationshipGraph:
    """
    Provides graph traversal utilities for problem relationships in Git repositories.
    
    This class builds and maintains a relationship graph that can be traversed
    efficiently to find complex relationships between problems.
    """
    
    def __init__(self, relationship_tracker: GitRelationshipTracker):
        """
        Initialize relationship graph.
        
        Args:
            relationship_tracker: GitRelationshipTracker instance
        """
        self.tracker = relationship_tracker
        self.repo_root = relationship_tracker.repo_root
        self._graph: Optional[Dict[str, RelationshipNode]] = None
        self._last_build_time: Optional[datetime] = None
    
    def build_graph(self, force_rebuild: bool = False) -> Dict[str, RelationshipNode]:
        """
        Build the complete relationship graph from the Git repository.
        
        Args:
            force_rebuild: Force rebuilding even if cache is valid
            
        Returns:
            Dictionary mapping problem_id to RelationshipNode
        """
        # Check if we need to rebuild
        if not force_rebuild and self._graph is not None:
            # Check if repository has been modified since last build
            if self._is_cache_valid():
                logger.debug("Using cached relationship graph")
                return self._graph
        
        logger.info("Building relationship graph from Git repository")
        
        graph = {}
        
        # Find all problems in the repository
        all_problems = self._find_all_problems()
        
        # Create nodes for all problems
        for problem_id, problem_info in all_problems.items():
            node = RelationshipNode(
                problem_id=problem_id,
                problem_type=problem_info['type'],
                metadata=problem_info.get('metadata', {})
            )
            graph[problem_id] = node
        
        # Build relationships
        for problem_id, node in graph.items():
            # Get parent relationship
            parent_relationship = self.tracker.get_parent(problem_id)
            if parent_relationship:
                node.parent_id = parent_relationship.parent_id
                
                # Add this problem as a child to its parent
                if parent_relationship.parent_id in graph:
                    parent_node = graph[parent_relationship.parent_id]
                    if problem_id not in parent_node.children:
                        parent_node.children.append(problem_id)
        
        self._graph = graph
        self._last_build_time = datetime.utcnow()
        
        logger.info(f"Built relationship graph with {len(graph)} nodes")
        return graph
    
    def get_relationship_path(self, from_problem: str, to_problem: str) -> Optional[List[str]]:
        """
        Find the shortest path between two problems in the relationship graph.
        
        Args:
            from_problem: Starting problem ID
            to_problem: Target problem ID
            
        Returns:
            List of problem IDs representing the path, or None if no path exists
        """
        logger.debug(f"Finding path from {from_problem} to {to_problem}")
        
        graph = self.build_graph()
        
        if from_problem not in graph or to_problem not in graph:
            logger.warning(f"One or both problems not found in graph: {from_problem}, {to_problem}")
            return None
        
        # Use BFS to find shortest path
        from collections import deque
        
        queue = deque([(from_problem, [from_problem])])
        visited = {from_problem}
        
        while queue:
            current_problem, path = queue.popleft()
            
            if current_problem == to_problem:
                logger.debug(f"Found path: {' -> '.join(path)}")
                return path
            
            current_node = graph[current_problem]
            
            # Check parent
            if current_node.parent_id and current_node.parent_id not in visited:
                visited.add(current_node.parent_id)
                queue.append((current_node.parent_id, path + [current_node.parent_id]))
            
            # Check children
            for child_id in current_node.children:
                if child_id not in visited:
                    visited.add(child_id)
                    queue.append((child_id, path + [child_id]))
        
        logger.debug(f"No path found from {from_problem} to {to_problem}")
        return None
    
    def get_common_ancestor(self, problem1: str, problem2: str) -> Optional[str]:
        """
        Find the lowest common ancestor of two problems.
        
        Args:
            problem1: First problem ID
            problem2: Second problem ID
            
        Returns:
            Problem ID of the common ancestor, or None if no common ancestor
        """
        logger.debug(f"Finding common ancestor of {problem1} and {problem2}")
        
        # Get ancestors of both problems
        ancestors1 = set(self.tracker.get_ancestors(problem1))
        ancestors1.add(problem1)  # Include the problem itself
        
        ancestors2 = set(self.tracker.get_ancestors(problem2))
        ancestors2.add(problem2)  # Include the problem itself
        
        # Find common ancestors
        common_ancestors = ancestors1.intersection(ancestors2)
        
        if not common_ancestors:
            logger.debug(f"No common ancestor found for {problem1} and {problem2}")
            return None
        
        # Find the lowest common ancestor (closest to the problems)
        graph = self.build_graph()
        
        # Calculate depth for each common ancestor
        ancestor_depths = {}
        for ancestor in common_ancestors:
            depth = self._calculate_depth(ancestor, graph)
            ancestor_depths[ancestor] = depth
        
        # Return the ancestor with maximum depth (lowest in the tree)
        lowest_ancestor = max(ancestor_depths.keys(), key=lambda x: ancestor_depths[x])
        
        logger.debug(f"Common ancestor of {problem1} and {problem2}: {lowest_ancestor}")
        return lowest_ancestor
    
    def get_subtree(self, root_problem: str, max_depth: Optional[int] = None) -> Dict[str, RelationshipNode]:
        """
        Get a subtree rooted at a specific problem.
        
        Args:
            root_problem: Root problem ID
            max_depth: Maximum depth to traverse (None for unlimited)
            
        Returns:
            Dictionary mapping problem_id to RelationshipNode for the subtree
        """
        logger.debug(f"Getting subtree rooted at {root_problem} (max_depth={max_depth})")
        
        graph = self.build_graph()
        
        if root_problem not in graph:
            logger.warning(f"Root problem not found in graph: {root_problem}")
            return {}
        
        subtree = {}
        visited = set()
        
        def traverse(problem_id: str, current_depth: int):
            if problem_id in visited:
                return
            
            if max_depth is not None and current_depth > max_depth:
                return
            
            visited.add(problem_id)
            if problem_id in graph:
                subtree[problem_id] = graph[problem_id]
                
                # Traverse children
                for child_id in graph[problem_id].children:
                    traverse(child_id, current_depth + 1)
        
        traverse(root_problem, 0)
        
        logger.debug(f"Subtree contains {len(subtree)} nodes")
        return subtree
    
    def get_problem_lineage(self, problem_id: str) -> Dict[str, Any]:
        """
        Get the complete lineage information for a problem.
        
        Args:
            problem_id: Problem ID to get lineage for
            
        Returns:
            Dictionary containing lineage information
        """
        logger.debug(f"Getting lineage for problem: {problem_id}")
        
        graph = self.build_graph()
        
        if problem_id not in graph:
            logger.warning(f"Problem not found in graph: {problem_id}")
            return {}
        
        node = graph[problem_id]
        
        # Get ancestors (from immediate parent to root)
        ancestors = self.tracker.get_ancestors(problem_id)
        
        # Get descendants (all children, grandchildren, etc.)
        descendants = self.tracker.get_descendants(problem_id)
        
        # Get siblings (problems with same parent)
        siblings = self.tracker.get_siblings(problem_id)
        
        # Calculate generation (distance from root)
        generation = len(ancestors)
        
        # Find root ancestor
        root_ancestor = ancestors[-1] if ancestors else problem_id
        
        lineage = {
            'problem_id': problem_id,
            'problem_type': node.problem_type,
            'generation': generation,
            'root_ancestor': root_ancestor,
            'immediate_parent': node.parent_id,
            'ancestors': ancestors,
            'siblings': siblings,
            'immediate_children': node.children,
            'descendants': descendants,
            'total_family_size': 1 + len(ancestors) + len(descendants),
            'metadata': node.metadata
        }
        
        logger.debug(f"Lineage for {problem_id}: generation {generation}, {len(descendants)} descendants")
        return lineage
    
    def find_problems_by_criteria(
        self,
        problem_type: Optional[str] = None,
        has_parent: Optional[bool] = None,
        has_children: Optional[bool] = None,
        generation: Optional[int] = None,
        max_generation: Optional[int] = None,
        min_generation: Optional[int] = None
    ) -> List[str]:
        """
        Find problems matching specific criteria in the relationship graph.
        
        Args:
            problem_type: Filter by problem type (canonical, derived, variant)
            has_parent: Filter by whether problem has a parent
            has_children: Filter by whether problem has children
            generation: Filter by exact generation (distance from root)
            max_generation: Filter by maximum generation
            min_generation: Filter by minimum generation
            
        Returns:
            List of problem IDs matching the criteria
        """
        logger.debug(f"Finding problems by criteria: type={problem_type}, has_parent={has_parent}, "
                    f"has_children={has_children}, generation={generation}")
        
        graph = self.build_graph()
        matching_problems = []
        
        for problem_id, node in graph.items():
            # Check problem type
            if problem_type and node.problem_type != problem_type:
                continue
            
            # Check parent existence
            if has_parent is not None:
                if has_parent and not node.parent_id:
                    continue
                if not has_parent and node.parent_id:
                    continue
            
            # Check children existence
            if has_children is not None:
                if has_children and not node.children:
                    continue
                if not has_children and node.children:
                    continue
            
            # Check generation criteria
            if any(gen_filter is not None for gen_filter in [generation, max_generation, min_generation]):
                problem_generation = len(self.tracker.get_ancestors(problem_id))
                
                if generation is not None and problem_generation != generation:
                    continue
                if max_generation is not None and problem_generation > max_generation:
                    continue
                if min_generation is not None and problem_generation < min_generation:
                    continue
            
            matching_problems.append(problem_id)
        
        logger.debug(f"Found {len(matching_problems)} problems matching criteria")
        return matching_problems
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the relationship graph.
        
        Returns:
            Dictionary containing graph statistics
        """
        logger.debug("Calculating graph statistics")
        
        graph = self.build_graph()
        
        # Basic counts
        total_problems = len(graph)
        canonical_count = len([n for n in graph.values() if n.problem_type == "canonical"])
        derived_count = len([n for n in graph.values() if n.problem_type == "derived"])
        variant_count = len([n for n in graph.values() if n.problem_type == "variant"])
        
        # Relationship counts
        problems_with_parents = len([n for n in graph.values() if n.parent_id])
        problems_with_children = len([n for n in graph.values() if n.children])
        
        # Generation statistics
        generations = [len(self.tracker.get_ancestors(pid)) for pid in graph.keys()]
        max_generation = max(generations) if generations else 0
        avg_generation = sum(generations) / len(generations) if generations else 0
        
        # Family size statistics
        family_sizes = []
        for problem_id in graph.keys():
            descendants = self.tracker.get_descendants(problem_id)
            family_sizes.append(len(descendants) + 1)  # +1 for the problem itself
        
        max_family_size = max(family_sizes) if family_sizes else 0
        avg_family_size = sum(family_sizes) / len(family_sizes) if family_sizes else 0
        
        # Find root problems (no parents)
        root_problems = [pid for pid, node in graph.items() if not node.parent_id]
        
        # Find leaf problems (no children)
        leaf_problems = [pid for pid, node in graph.items() if not node.children]
        
        statistics = {
            'total_problems': total_problems,
            'canonical_problems': canonical_count,
            'derived_problems': derived_count,
            'variant_problems': variant_count,
            'problems_with_parents': problems_with_parents,
            'problems_with_children': problems_with_children,
            'root_problems': len(root_problems),
            'leaf_problems': len(leaf_problems),
            'max_generation': max_generation,
            'average_generation': round(avg_generation, 2),
            'max_family_size': max_family_size,
            'average_family_size': round(avg_family_size, 2),
            'root_problem_ids': root_problems[:10],  # Show first 10
            'leaf_problem_ids': leaf_problems[:10]   # Show first 10
        }
        
        logger.debug(f"Graph statistics: {total_problems} problems, {max_generation} max generation")
        return statistics
    
    def visualize_graph(self, output_format: str = "text") -> str:
        """
        Create a text visualization of the relationship graph.
        
        Args:
            output_format: Output format ("text" or "dot")
            
        Returns:
            String representation of the graph
        """
        logger.debug(f"Visualizing graph in {output_format} format")
        
        graph = self.build_graph()
        
        if output_format == "dot":
            return self._generate_dot_graph(graph)
        else:
            return self._generate_text_graph(graph)
    
    def _find_all_problems(self) -> Dict[str, Dict[str, Any]]:
        """Find all problems in the repository with their basic information."""
        problems = {}
        
        # Check canonical problems
        canonical_dir = self.repo_root / "canonical"
        if canonical_dir.exists():
            for problem_dir in canonical_dir.iterdir():
                if problem_dir.is_dir():
                    problems[problem_dir.name] = {
                        'type': 'canonical',
                        'path': problem_dir
                    }
        
        # Check derived problems
        derived_dir = self.repo_root / "derived"
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir():
                    problems[problem_dir.name] = {
                        'type': 'derived',
                        'path': problem_dir
                    }
        
        # Check variant problems
        variants_dir = self.repo_root / "variants"
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir():
                    problems[problem_dir.name] = {
                        'type': 'variant',
                        'path': problem_dir
                    }
        
        return problems
    
    def _is_cache_valid(self) -> bool:
        """Check if the cached graph is still valid."""
        if not self._last_build_time:
            return False
        
        # Simple check: if it's been more than 5 minutes, rebuild
        time_since_build = datetime.utcnow() - self._last_build_time
        return time_since_build.total_seconds() < 300  # 5 minutes
    
    def _calculate_depth(self, problem_id: str, graph: Dict[str, RelationshipNode]) -> int:
        """Calculate the depth of a problem in the graph (distance from root)."""
        if problem_id not in graph:
            return 0
        
        node = graph[problem_id]
        if not node.parent_id:
            return 0  # Root node
        
        return 1 + self._calculate_depth(node.parent_id, graph)
    
    def _generate_text_graph(self, graph: Dict[str, RelationshipNode]) -> str:
        """Generate a text representation of the graph."""
        lines = ["Relationship Graph:", "=" * 50]
        
        # Find root problems
        root_problems = [pid for pid, node in graph.items() if not node.parent_id]
        
        def add_subtree(problem_id: str, indent: int = 0):
            if problem_id not in graph:
                return
            
            node = graph[problem_id]
            prefix = "  " * indent + ("├─ " if indent > 0 else "")
            lines.append(f"{prefix}{problem_id} ({node.problem_type})")
            
            # Add children
            for child_id in sorted(node.children):
                add_subtree(child_id, indent + 1)
        
        # Add each root and its subtree
        for root_id in sorted(root_problems):
            add_subtree(root_id)
            lines.append("")  # Empty line between trees
        
        return "\n".join(lines)
    
    def _generate_dot_graph(self, graph: Dict[str, RelationshipNode]) -> str:
        """Generate a DOT format representation of the graph."""
        lines = [
            "digraph ProblemRelationships {",
            "  rankdir=TB;",
            "  node [shape=box, style=rounded];",
            ""
        ]
        
        # Add nodes with styling based on type
        for problem_id, node in graph.items():
            color = {
                'canonical': 'lightblue',
                'derived': 'lightgreen',
                'variant': 'lightyellow'
            }.get(node.problem_type, 'white')
            
            lines.append(f'  "{problem_id}" [fillcolor={color}, style=filled];')
        
        lines.append("")
        
        # Add edges
        for problem_id, node in graph.items():
            if node.parent_id:
                lines.append(f'  "{node.parent_id}" -> "{problem_id}";')
        
        lines.append("}")
        
        return "\n".join(lines)


class GitRelationshipValidator:
    """
    Provides validation and consistency checking for problem relationships.
    
    This class validates relationship integrity, detects inconsistencies,
    and provides repair mechanisms for relationship data.
    """
    
    def __init__(self, relationship_tracker: GitRelationshipTracker):
        """
        Initialize relationship validator.
        
        Args:
            relationship_tracker: GitRelationshipTracker instance
        """
        self.tracker = relationship_tracker
        self.repo_root = relationship_tracker.repo_root
    
    def validate_all_relationships(self) -> Dict[str, List[str]]:
        """
        Validate all relationships in the repository.
        
        Returns:
            Dictionary mapping problem_id to list of validation errors
        """
        logger.info("Validating all relationships in repository")
        
        validation_results = {}
        
        # Find all problems with parent relationships
        problems_with_parents = self._find_problems_with_parents()
        
        for problem_id in problems_with_parents:
            errors = self.validate_problem_relationships(problem_id)
            if errors:
                validation_results[problem_id] = errors
        
        # Check for orphaned relationships
        orphaned_errors = self._check_for_orphaned_relationships()
        if orphaned_errors:
            validation_results['_orphaned_relationships'] = orphaned_errors
        
        # Check for circular dependencies
        circular_errors = self._check_for_circular_dependencies()
        if circular_errors:
            validation_results['_circular_dependencies'] = circular_errors
        
        logger.info(f"Validation complete. Found issues in {len(validation_results)} problems")
        return validation_results
    
    def validate_problem_relationships(self, problem_id: str) -> List[str]:
        """
        Validate relationships for a specific problem.
        
        Args:
            problem_id: Problem ID to validate
            
        Returns:
            List of validation error messages
        """
        logger.debug(f"Validating relationships for problem: {problem_id}")
        
        errors = []
        
        # Check if problem directory exists
        problem_dir = self.tracker._find_problem_directory(problem_id)
        if not problem_dir:
            errors.append(f"Problem directory not found: {problem_id}")
            return errors
        
        # Check parent.yaml file if it exists
        parent_file = problem_dir / "parent.yaml"
        if parent_file.exists():
            parent_errors = self._validate_parent_metadata_file(problem_id, parent_file)
            errors.extend(parent_errors)
        
        # Check metadata.yaml file
        metadata_file = problem_dir / "metadata.yaml"
        if metadata_file.exists():
            metadata_errors = self._validate_metadata_consistency(problem_id, metadata_file)
            errors.extend(metadata_errors)
        else:
            errors.append(f"Missing metadata.yaml file: {problem_id}")
        
        # Check directory naming consistency
        naming_errors = self._validate_directory_naming(problem_id, problem_dir)
        errors.extend(naming_errors)
        
        # Check parent-child consistency
        if parent_file.exists():
            consistency_errors = self._validate_parent_child_consistency(problem_id)
            errors.extend(consistency_errors)
        
        logger.debug(f"Found {len(errors)} validation errors for problem: {problem_id}")
        return errors
    
    def check_relationship_integrity(self) -> Dict[str, Any]:
        """
        Check the overall integrity of the relationship system.
        
        Returns:
            Dictionary containing integrity check results
        """
        logger.info("Checking relationship integrity")
        
        integrity_report = {
            'total_problems': 0,
            'problems_with_parents': 0,
            'problems_with_children': 0,
            'orphaned_children': [],
            'missing_parents': [],
            'circular_dependencies': [],
            'inconsistent_relationships': [],
            'directory_naming_issues': [],
            'metadata_inconsistencies': []
        }
        
        # Build relationship graph for analysis
        try:
            from .git_relationships import GitRelationshipGraph
            graph = GitRelationshipGraph(self.tracker)
            graph_data = graph.build_graph()
            
            integrity_report['total_problems'] = len(graph_data)
            
            for problem_id, node in graph_data.items():
                # Count problems with parents and children
                if node.parent_id:
                    integrity_report['problems_with_parents'] += 1
                if node.children:
                    integrity_report['problems_with_children'] += 1
                
                # Check for missing parents
                if node.parent_id and node.parent_id not in graph_data:
                    integrity_report['missing_parents'].append({
                        'child': problem_id,
                        'missing_parent': node.parent_id
                    })
                
                # Validate individual problem
                errors = self.validate_problem_relationships(problem_id)
                if errors:
                    for error in errors:
                        if 'directory naming' in error.lower():
                            integrity_report['directory_naming_issues'].append({
                                'problem_id': problem_id,
                                'error': error
                            })
                        elif 'metadata' in error.lower():
                            integrity_report['metadata_inconsistencies'].append({
                                'problem_id': problem_id,
                                'error': error
                            })
                        else:
                            integrity_report['inconsistent_relationships'].append({
                                'problem_id': problem_id,
                                'error': error
                            })
            
            # Check for circular dependencies
            circular_deps = self._check_for_circular_dependencies()
            integrity_report['circular_dependencies'] = circular_deps
            
        except Exception as e:
            logger.error(f"Error during integrity check: {e}")
            integrity_report['error'] = str(e)
        
        logger.info(f"Integrity check complete. Found {len(integrity_report['missing_parents'])} missing parents, "
                   f"{len(integrity_report['circular_dependencies'])} circular dependencies")
        
        return integrity_report
    
    def repair_relationships(self, dry_run: bool = True) -> Dict[str, Any]:
        """
        Attempt to repair relationship inconsistencies.
        
        Args:
            dry_run: If True, only report what would be repaired without making changes
            
        Returns:
            Dictionary containing repair results
        """
        logger.info(f"{'Simulating' if dry_run else 'Performing'} relationship repairs")
        
        repair_report = {
            'repairs_attempted': 0,
            'repairs_successful': 0,
            'repairs_failed': 0,
            'actions_taken': [],
            'errors': []
        }
        
        # Get validation results
        validation_results = self.validate_all_relationships()
        
        for problem_id, errors in validation_results.items():
            if problem_id.startswith('_'):  # Skip special categories
                continue
            
            for error in errors:
                repair_report['repairs_attempted'] += 1
                
                try:
                    if self._attempt_repair(problem_id, error, dry_run):
                        repair_report['repairs_successful'] += 1
                        repair_report['actions_taken'].append({
                            'problem_id': problem_id,
                            'error': error,
                            'action': 'repaired' if not dry_run else 'would_repair'
                        })
                    else:
                        repair_report['repairs_failed'] += 1
                        repair_report['errors'].append({
                            'problem_id': problem_id,
                            'error': error,
                            'reason': 'repair_not_implemented'
                        })
                        
                except Exception as e:
                    repair_report['repairs_failed'] += 1
                    repair_report['errors'].append({
                        'problem_id': problem_id,
                        'error': error,
                        'reason': str(e)
                    })
        
        logger.info(f"Repair {'simulation' if dry_run else 'operation'} complete. "
                   f"{repair_report['repairs_successful']} successful, "
                   f"{repair_report['repairs_failed']} failed")
        
        return repair_report
    
    def _find_problems_with_parents(self) -> List[str]:
        """Find all problems that have parent.yaml files."""
        problems = []
        
        # Check derived problems
        derived_dir = self.repo_root / "derived"
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir() and (problem_dir / "parent.yaml").exists():
                    problems.append(problem_dir.name)
        
        # Check variant problems
        variants_dir = self.repo_root / "variants"
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir() and (problem_dir / "parent.yaml").exists():
                    problems.append(problem_dir.name)
        
        return problems
    
    def _validate_parent_metadata_file(self, problem_id: str, parent_file: Path) -> List[str]:
        """Validate the parent.yaml file for a problem."""
        errors = []
        
        try:
            with open(parent_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Try to deserialize
            from .git_schemas import GitProblemSchema
            parent_metadata = GitProblemSchema.deserialize_parent_metadata(content)
            
            # Validate parent exists
            if not self.tracker._problem_exists(parent_metadata.parent_id):
                errors.append(f"Parent problem does not exist: {parent_metadata.parent_id}")
            
            # Validate relationship type consistency
            if parent_metadata.relationship_type == RelationshipType.DERIVED:
                if not parent_metadata.derived_type:
                    errors.append("Missing derived_type for derived relationship")
                if parent_metadata.variant_strategy:
                    errors.append("variant_strategy should not be set for derived relationship")
            elif parent_metadata.relationship_type == RelationshipType.VARIANT:
                if not parent_metadata.variant_strategy:
                    errors.append("Missing variant_strategy for variant relationship")
                if parent_metadata.derived_type:
                    errors.append("derived_type should not be set for variant relationship")
            
        except Exception as e:
            errors.append(f"Invalid parent.yaml file: {e}")
        
        return errors
    
    def _validate_metadata_consistency(self, problem_id: str, metadata_file: Path) -> List[str]:
        """Validate metadata.yaml consistency."""
        errors = []
        
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Try to deserialize
            from .git_schemas import GitProblemSchema
            metadata = GitProblemSchema.deserialize_canonical_metadata(content)
            
            # Check if problem_id in metadata matches directory name
            if metadata.problem_id != problem_id:
                errors.append(f"Metadata problem_id '{metadata.problem_id}' does not match directory name '{problem_id}'")
            
        except Exception as e:
            errors.append(f"Invalid metadata.yaml file: {e}")
        
        return errors
    
    def _validate_directory_naming(self, problem_id: str, problem_dir: Path) -> List[str]:
        """Validate directory naming conventions."""
        errors = []
        
        # Check if directory name matches expected patterns
        dir_name = problem_dir.name
        parent_dir = problem_dir.parent.name
        
        if parent_dir == "derived":
            # Should be in format: parent_id_derived_type
            if "_" not in dir_name:
                errors.append(f"Invalid derived problem directory name: {dir_name}")
            else:
                parts = dir_name.split("_")
                if len(parts) < 2:
                    errors.append(f"Invalid derived problem directory name format: {dir_name}")
        
        elif parent_dir == "variants":
            # Should be in format: parent_id_var_number
            if "_var_" not in dir_name:
                errors.append(f"Invalid variant problem directory name: {dir_name}")
            else:
                parts = dir_name.split("_var_")
                if len(parts) != 2:
                    errors.append(f"Invalid variant problem directory name format: {dir_name}")
                try:
                    int(parts[1])  # Should be a number
                except ValueError:
                    errors.append(f"Invalid variant number in directory name: {dir_name}")
        
        elif parent_dir == "canonical":
            # Should be a simple problem ID
            if "_var_" in dir_name or len(dir_name.split("_")) > 2:
                errors.append(f"Invalid canonical problem directory name: {dir_name}")
        
        return errors
    
    def _validate_parent_child_consistency(self, problem_id: str) -> List[str]:
        """Validate parent-child relationship consistency."""
        errors = []
        
        # Get parent relationship
        parent_relationship = self.tracker.get_parent(problem_id)
        if not parent_relationship:
            return errors
        
        # Check if parent lists this problem as a child
        parent_children = self.tracker.get_children(parent_relationship.parent_id)
        child_ids = [child.child_id for child in parent_children]
        
        if problem_id not in child_ids:
            errors.append(f"Parent {parent_relationship.parent_id} does not list {problem_id} as a child")
        
        return errors
    
    def _check_for_orphaned_relationships(self) -> List[str]:
        """Check for orphaned relationship files."""
        errors = []
        
        # Find all parent.yaml files
        for subdir in ["derived", "variants"]:
            subdir_path = self.repo_root / subdir
            if not subdir_path.exists():
                continue
            
            for problem_dir in subdir_path.iterdir():
                if not problem_dir.is_dir():
                    continue
                
                parent_file = problem_dir / "parent.yaml"
                if parent_file.exists():
                    try:
                        with open(parent_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        from .git_schemas import GitProblemSchema
                        parent_metadata = GitProblemSchema.deserialize_parent_metadata(content)
                        
                        # Check if parent exists
                        if not self.tracker._problem_exists(parent_metadata.parent_id):
                            errors.append(f"Orphaned relationship: {problem_dir.name} references non-existent parent {parent_metadata.parent_id}")
                    
                    except Exception as e:
                        errors.append(f"Error reading parent.yaml in {problem_dir.name}: {e}")
        
        return errors
    
    def _check_for_circular_dependencies(self) -> List[str]:
        """Check for circular dependencies in relationships."""
        errors = []
        
        # Get all problems with parents
        problems_with_parents = self._find_problems_with_parents()
        
        for problem_id in problems_with_parents:
            visited = set()
            path = []
            
            if self._has_circular_dependency(problem_id, visited, path):
                cycle_description = " -> ".join(path + [problem_id])
                errors.append(f"Circular dependency detected: {cycle_description}")
        
        return errors
    
    def _has_circular_dependency(self, problem_id: str, visited: Set[str], path: List[str]) -> bool:
        """Check if a problem has circular dependencies using DFS."""
        if problem_id in visited:
            return True
        
        visited.add(problem_id)
        path.append(problem_id)
        
        # Get parent
        parent_relationship = self.tracker.get_parent(problem_id)
        if parent_relationship:
            if self._has_circular_dependency(parent_relationship.parent_id, visited, path):
                return True
        
        visited.remove(problem_id)
        path.pop()
        return False
    
    def _attempt_repair(self, problem_id: str, error: str, dry_run: bool) -> bool:
        """Attempt to repair a specific error."""
        # This is a basic implementation - more sophisticated repairs could be added
        
        if "Missing metadata.yaml file" in error:
            return self._repair_missing_metadata(problem_id, dry_run)
        elif "does not match directory name" in error:
            return self._repair_metadata_problem_id(problem_id, dry_run)
        elif "Parent problem does not exist" in error:
            # This would require more complex logic to decide what to do
            return False
        
        return False
    
    def _repair_missing_metadata(self, problem_id: str, dry_run: bool) -> bool:
        """Repair missing metadata.yaml file."""
        if dry_run:
            logger.info(f"Would create missing metadata.yaml for {problem_id}")
            return True
        
        problem_dir = self.tracker._find_problem_directory(problem_id)
        if not problem_dir:
            return False
        
        # Create basic metadata
        from .git_schemas import CanonicalProblemMetadata
        from .schemas import Subject
        
        metadata = CanonicalProblemMetadata(
            problem_id=problem_id,
            subject=Subject.PHYSICS,  # Default
            difficulty=2
        )
        
        metadata_file = problem_dir / "metadata.yaml"
        try:
            from .git_schemas import GitProblemSchema
            with open(metadata_file, 'w', encoding='utf-8') as f:
                f.write(GitProblemSchema.serialize_canonical_metadata(metadata))
            
            logger.info(f"Created missing metadata.yaml for {problem_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create metadata.yaml for {problem_id}: {e}")
            return False
    
    def _repair_metadata_problem_id(self, problem_id: str, dry_run: bool) -> bool:
        """Repair metadata problem_id mismatch."""
        if dry_run:
            logger.info(f"Would fix metadata problem_id for {problem_id}")
            return True
        
        problem_dir = self.tracker._find_problem_directory(problem_id)
        if not problem_dir:
            return False
        
        metadata_file = problem_dir / "metadata.yaml"
        if not metadata_file.exists():
            return False
        
        try:
            # Read current metadata
            with open(metadata_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            from .git_schemas import GitProblemSchema
            metadata = GitProblemSchema.deserialize_canonical_metadata(content)
            
            # Fix the problem_id
            metadata.problem_id = problem_id
            
            # Write back
            with open(metadata_file, 'w', encoding='utf-8') as f:
                f.write(GitProblemSchema.serialize_canonical_metadata(metadata))
            
            logger.info(f"Fixed metadata problem_id for {problem_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to fix metadata problem_id for {problem_id}: {e}")
            return False


class GitRelationshipReporter:
    """
    Provides querying and reporting capabilities for problem relationships.
    
    This class offers various ways to query and generate reports about
    problem relationships in Git repositories.
    """
    
    def __init__(self, relationship_tracker: GitRelationshipTracker):
        """
        Initialize relationship reporter.
        
        Args:
            relationship_tracker: GitRelationshipTracker instance
        """
        self.tracker = relationship_tracker
        self.repo_root = relationship_tracker.repo_root
        self.graph = GitRelationshipGraph(relationship_tracker)
    
    def generate_relationship_report(self, output_format: str = "text") -> str:
        """
        Generate a comprehensive relationship report.
        
        Args:
            output_format: Output format ("text", "json", "markdown")
            
        Returns:
            Formatted relationship report
        """
        logger.info(f"Generating relationship report in {output_format} format")
        
        # Gather data
        stats = self.graph.get_graph_statistics()
        
        if output_format == "json":
            import json
            return json.dumps(stats, indent=2)
        elif output_format == "markdown":
            return self._generate_markdown_report(stats)
        else:
            return self._generate_text_report(stats)
    
    def query_problems_by_relationship(
        self,
        relationship_type: Optional[RelationshipType] = None,
        parent_id: Optional[str] = None,
        derived_type: Optional[ProblemFormType] = None,
        variant_strategy: Optional[VariantStrategy] = None,
        status: Optional[ProblemStatus] = None
    ) -> List[Dict[str, Any]]:
        """
        Query problems based on relationship criteria.
        
        Args:
            relationship_type: Filter by relationship type
            parent_id: Filter by specific parent
            derived_type: Filter by derived problem type
            variant_strategy: Filter by variant strategy
            status: Filter by relationship status
            
        Returns:
            List of problem information dictionaries
        """
        logger.debug(f"Querying problems by relationship: type={relationship_type}, "
                    f"parent={parent_id}, derived_type={derived_type}")
        
        results = []
        
        # Find all problems with parent relationships
        problems_with_parents = self._find_problems_with_parents()
        
        for problem_id in problems_with_parents:
            try:
                # Get relationship information
                parent_relationship = self.tracker.get_parent(problem_id)
                if not parent_relationship:
                    continue
                
                # Apply filters
                if relationship_type and parent_relationship.relationship_type != relationship_type:
                    continue
                
                if parent_id and parent_relationship.parent_id != parent_id:
                    continue
                
                if derived_type and parent_relationship.derived_type != derived_type:
                    continue
                
                if variant_strategy and parent_relationship.variant_strategy != variant_strategy:
                    continue
                
                if status and parent_relationship.status != status:
                    continue
                
                # Get additional problem information
                problem_info = self._get_problem_info(problem_id)
                problem_info['relationship'] = {
                    'parent_id': parent_relationship.parent_id,
                    'relationship_type': parent_relationship.relationship_type.value,
                    'derived_type': parent_relationship.derived_type.value if parent_relationship.derived_type else None,
                    'variant_strategy': parent_relationship.variant_strategy.value if parent_relationship.variant_strategy else None,
                    'variant_number': parent_relationship.variant_number,
                    'status': parent_relationship.status.value,
                    'created_at': parent_relationship.created_at.isoformat() if parent_relationship.created_at else None
                }
                
                results.append(problem_info)
                
            except Exception as e:
                logger.warning(f"Error processing problem {problem_id}: {e}")
                continue
        
        logger.debug(f"Found {len(results)} problems matching relationship criteria")
        return results
    
    def get_family_tree_report(self, root_problem_id: str) -> Dict[str, Any]:
        """
        Generate a family tree report for a specific problem.
        
        Args:
            root_problem_id: Root problem to generate tree for
            
        Returns:
            Dictionary containing family tree information
        """
        logger.debug(f"Generating family tree report for: {root_problem_id}")
        
        # Get the subtree
        subtree = self.graph.get_subtree(root_problem_id)
        
        if not subtree:
            return {
                'error': f'Problem not found: {root_problem_id}',
                'root_problem_id': root_problem_id
            }
        
        # Build family tree structure
        family_tree = {
            'root_problem_id': root_problem_id,
            'total_descendants': len(subtree) - 1,  # Exclude root
            'generations': {},
            'problem_details': {},
            'relationship_summary': {
                'total_derived': 0,
                'total_variants': 0,
                'derived_by_type': {},
                'variants_by_strategy': {}
            }
        }
        
        # Organize by generation
        for problem_id, node in subtree.items():
            generation = len(self.tracker.get_ancestors(problem_id))
            
            if generation not in family_tree['generations']:
                family_tree['generations'][generation] = []
            
            family_tree['generations'][generation].append(problem_id)
            
            # Get detailed problem information
            problem_info = self._get_problem_info(problem_id)
            family_tree['problem_details'][problem_id] = problem_info
            
            # Update relationship summary
            if problem_id != root_problem_id:  # Don't count root
                parent_relationship = self.tracker.get_parent(problem_id)
                if parent_relationship:
                    if parent_relationship.relationship_type == RelationshipType.DERIVED:
                        family_tree['relationship_summary']['total_derived'] += 1
                        derived_type = parent_relationship.derived_type.value
                        family_tree['relationship_summary']['derived_by_type'][derived_type] = \
                            family_tree['relationship_summary']['derived_by_type'].get(derived_type, 0) + 1
                    
                    elif parent_relationship.relationship_type == RelationshipType.VARIANT:
                        family_tree['relationship_summary']['total_variants'] += 1
                        variant_strategy = parent_relationship.variant_strategy.value
                        family_tree['relationship_summary']['variants_by_strategy'][variant_strategy] = \
                            family_tree['relationship_summary']['variants_by_strategy'].get(variant_strategy, 0) + 1
        
        logger.debug(f"Family tree for {root_problem_id}: {len(subtree)} total problems, "
                    f"{len(family_tree['generations'])} generations")
        
        return family_tree
    
    def get_relationship_timeline(
        self,
        problem_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get a timeline of relationship creation events.
        
        Args:
            problem_id: Filter by specific problem (and its descendants)
            start_date: Filter by start date
            end_date: Filter by end date
            
        Returns:
            List of timeline events sorted by date
        """
        logger.debug(f"Generating relationship timeline for problem: {problem_id}")
        
        timeline_events = []
        
        # Determine which problems to include
        if problem_id:
            # Include the problem and all its descendants
            descendants = self.tracker.get_descendants(problem_id)
            problems_to_check = [problem_id] + descendants
        else:
            # Include all problems with parents
            problems_to_check = self._find_problems_with_parents()
        
        for pid in problems_to_check:
            try:
                parent_relationship = self.tracker.get_parent(pid)
                if not parent_relationship or not parent_relationship.created_at:
                    continue
                
                # Apply date filters
                if start_date and parent_relationship.created_at < start_date:
                    continue
                if end_date and parent_relationship.created_at > end_date:
                    continue
                
                event = {
                    'timestamp': parent_relationship.created_at.isoformat(),
                    'event_type': 'relationship_created',
                    'child_problem_id': pid,
                    'parent_problem_id': parent_relationship.parent_id,
                    'relationship_type': parent_relationship.relationship_type.value,
                    'derived_type': parent_relationship.derived_type.value if parent_relationship.derived_type else None,
                    'variant_strategy': parent_relationship.variant_strategy.value if parent_relationship.variant_strategy else None,
                    'variant_number': parent_relationship.variant_number,
                    'status': parent_relationship.status.value
                }
                
                timeline_events.append(event)
                
            except Exception as e:
                logger.warning(f"Error processing timeline for problem {pid}: {e}")
                continue
        
        # Sort by timestamp
        timeline_events.sort(key=lambda x: x['timestamp'])
        
        logger.debug(f"Generated timeline with {len(timeline_events)} events")
        return timeline_events
    
    def get_relationship_metrics(self) -> Dict[str, Any]:
        """
        Get detailed metrics about relationships in the repository.
        
        Returns:
            Dictionary containing various relationship metrics
        """
        logger.debug("Calculating relationship metrics")
        
        # Get basic statistics
        stats = self.graph.get_graph_statistics()
        
        # Calculate additional metrics
        metrics = {
            'basic_stats': stats,
            'relationship_distribution': {
                'derived_problems': {},
                'variant_problems': {}
            },
            'generation_analysis': {
                'problems_by_generation': {},
                'average_children_per_problem': 0,
                'max_children_per_problem': 0,
                'problems_with_most_children': []
            },
            'status_distribution': {},
            'creation_patterns': {
                'problems_created_by_month': {},
                'most_active_creators': {}
            }
        }
        
        # Analyze all problems with relationships
        problems_with_parents = self._find_problems_with_parents()
        
        # Distribution analysis
        for problem_id in problems_with_parents:
            try:
                parent_relationship = self.tracker.get_parent(problem_id)
                if not parent_relationship:
                    continue
                
                # Relationship type distribution
                if parent_relationship.relationship_type == RelationshipType.DERIVED:
                    derived_type = parent_relationship.derived_type.value
                    metrics['relationship_distribution']['derived_problems'][derived_type] = \
                        metrics['relationship_distribution']['derived_problems'].get(derived_type, 0) + 1
                
                elif parent_relationship.relationship_type == RelationshipType.VARIANT:
                    variant_strategy = parent_relationship.variant_strategy.value
                    metrics['relationship_distribution']['variant_problems'][variant_strategy] = \
                        metrics['relationship_distribution']['variant_problems'].get(variant_strategy, 0) + 1
                
                # Status distribution
                status = parent_relationship.status.value
                metrics['status_distribution'][status] = \
                    metrics['status_distribution'].get(status, 0) + 1
                
                # Generation analysis
                generation = len(self.tracker.get_ancestors(problem_id))
                metrics['generation_analysis']['problems_by_generation'][generation] = \
                    metrics['generation_analysis']['problems_by_generation'].get(generation, 0) + 1
                
                # Creation patterns
                if parent_relationship.created_at:
                    month_key = parent_relationship.created_at.strftime('%Y-%m')
                    metrics['creation_patterns']['problems_created_by_month'][month_key] = \
                        metrics['creation_patterns']['problems_created_by_month'].get(month_key, 0) + 1
                
            except Exception as e:
                logger.warning(f"Error analyzing metrics for problem {problem_id}: {e}")
                continue
        
        # Calculate children statistics
        graph_data = self.graph.build_graph()
        children_counts = [len(node.children) for node in graph_data.values()]
        
        if children_counts:
            metrics['generation_analysis']['average_children_per_problem'] = \
                round(sum(children_counts) / len(children_counts), 2)
            metrics['generation_analysis']['max_children_per_problem'] = max(children_counts)
            
            # Find problems with most children
            max_children = metrics['generation_analysis']['max_children_per_problem']
            metrics['generation_analysis']['problems_with_most_children'] = [
                problem_id for problem_id, node in graph_data.items()
                if len(node.children) == max_children
            ]
        
        logger.debug("Relationship metrics calculation complete")
        return metrics
    
    def search_problems_by_content(
        self,
        search_term: str,
        search_in: List[str] = None,
        include_relationships: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Search for problems based on content and optionally include relationship info.
        
        Args:
            search_term: Term to search for
            search_in: List of fields to search in ('metadata', 'latex', 'relationships')
            include_relationships: Whether to include relationship information
            
        Returns:
            List of matching problems with their information
        """
        if search_in is None:
            search_in = ['metadata', 'latex']
        
        logger.debug(f"Searching problems for term: '{search_term}' in fields: {search_in}")
        
        results = []
        
        # Get all problems
        graph_data = self.graph.build_graph()
        
        for problem_id, node in graph_data.items():
            match_found = False
            match_details = []
            
            try:
                # Search in metadata
                if 'metadata' in search_in:
                    problem_info = self._get_problem_info(problem_id)
                    metadata_text = str(problem_info.get('metadata', {})).lower()
                    if search_term.lower() in metadata_text:
                        match_found = True
                        match_details.append('metadata')
                
                # Search in LaTeX content
                if 'latex' in search_in:
                    latex_content = self._get_latex_content(problem_id)
                    if latex_content and search_term.lower() in latex_content.lower():
                        match_found = True
                        match_details.append('latex')
                
                # Search in relationship information
                if 'relationships' in search_in and include_relationships:
                    parent_relationship = self.tracker.get_parent(problem_id)
                    if parent_relationship:
                        relationship_text = f"{parent_relationship.parent_id} {parent_relationship.relationship_type.value}"
                        if parent_relationship.derived_type:
                            relationship_text += f" {parent_relationship.derived_type.value}"
                        if parent_relationship.variant_strategy:
                            relationship_text += f" {parent_relationship.variant_strategy.value}"
                        
                        if search_term.lower() in relationship_text.lower():
                            match_found = True
                            match_details.append('relationships')
                
                if match_found:
                    result = self._get_problem_info(problem_id)
                    result['match_details'] = match_details
                    
                    if include_relationships:
                        parent_relationship = self.tracker.get_parent(problem_id)
                        if parent_relationship:
                            result['relationship'] = {
                                'parent_id': parent_relationship.parent_id,
                                'relationship_type': parent_relationship.relationship_type.value,
                                'derived_type': parent_relationship.derived_type.value if parent_relationship.derived_type else None,
                                'variant_strategy': parent_relationship.variant_strategy.value if parent_relationship.variant_strategy else None
                            }
                    
                    results.append(result)
                
            except Exception as e:
                logger.warning(f"Error searching problem {problem_id}: {e}")
                continue
        
        logger.debug(f"Search found {len(results)} matching problems")
        return results
    
    def _find_problems_with_parents(self) -> List[str]:
        """Find all problems that have parent.yaml files."""
        problems = []
        
        # Check derived problems
        derived_dir = self.repo_root / "derived"
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir() and (problem_dir / "parent.yaml").exists():
                    problems.append(problem_dir.name)
        
        # Check variant problems
        variants_dir = self.repo_root / "variants"
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir() and (problem_dir / "parent.yaml").exists():
                    problems.append(problem_dir.name)
        
        return problems
    
    def _get_problem_info(self, problem_id: str) -> Dict[str, Any]:
        """Get basic information about a problem."""
        problem_dir = self.tracker._find_problem_directory(problem_id)
        if not problem_dir:
            return {'problem_id': problem_id, 'error': 'Problem directory not found'}
        
        info = {
            'problem_id': problem_id,
            'problem_type': problem_dir.parent.name,  # canonical, derived, variants
            'directory_path': str(problem_dir)
        }
        
        # Try to read metadata
        metadata_file = problem_dir / "metadata.yaml"
        if metadata_file.exists():
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                from .git_schemas import GitProblemSchema
                metadata = GitProblemSchema.deserialize_canonical_metadata(content)
                
                info['metadata'] = {
                    'subject': metadata.subject.value,
                    'chapter': metadata.chapter,
                    'topics': metadata.topics,
                    'difficulty': metadata.difficulty,
                    'tags': metadata.tags,
                    'status': metadata.status.value,
                    'created_at': metadata.created_at.isoformat(),
                    'created_by': metadata.created_by
                }
                
            except Exception as e:
                info['metadata_error'] = str(e)
        
        return info
    
    def _get_latex_content(self, problem_id: str) -> Optional[str]:
        """Get LaTeX content for a problem."""
        problem_dir = self.tracker._find_problem_directory(problem_id)
        if not problem_dir:
            return None
        
        problem_file = problem_dir / "problem.tex"
        if problem_file.exists():
            try:
                with open(problem_file, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception:
                return None
        
        return None
    
    def _generate_text_report(self, stats: Dict[str, Any]) -> str:
        """Generate a text format relationship report."""
        lines = [
            "Problem Relationship Report",
            "=" * 50,
            "",
            f"Total Problems: {stats['total_problems']}",
            f"  - Canonical: {stats['canonical_problems']}",
            f"  - Derived: {stats['derived_problems']}",
            f"  - Variants: {stats['variant_problems']}",
            "",
            f"Relationship Statistics:",
            f"  - Problems with parents: {stats['problems_with_parents']}",
            f"  - Problems with children: {stats['problems_with_children']}",
            f"  - Root problems: {stats['root_problems']}",
            f"  - Leaf problems: {stats['leaf_problems']}",
            "",
            f"Generation Analysis:",
            f"  - Maximum generation depth: {stats['max_generation']}",
            f"  - Average generation: {stats['average_generation']}",
            "",
            f"Family Size Analysis:",
            f"  - Maximum family size: {stats['max_family_size']}",
            f"  - Average family size: {stats['average_family_size']}",
            "",
            "Sample Root Problems:",
        ]
        
        for root_id in stats['root_problem_ids']:
            lines.append(f"  - {root_id}")
        
        lines.extend([
            "",
            "Sample Leaf Problems:",
        ])
        
        for leaf_id in stats['leaf_problem_ids']:
            lines.append(f"  - {leaf_id}")
        
        return "\n".join(lines)
    
    def _generate_markdown_report(self, stats: Dict[str, Any]) -> str:
        """Generate a markdown format relationship report."""
        lines = [
            "# Problem Relationship Report",
            "",
            "## Overview",
            "",
            f"- **Total Problems**: {stats['total_problems']}",
            f"  - Canonical: {stats['canonical_problems']}",
            f"  - Derived: {stats['derived_problems']}",
            f"  - Variants: {stats['variant_problems']}",
            "",
            "## Relationship Statistics",
            "",
            f"- **Problems with parents**: {stats['problems_with_parents']}",
            f"- **Problems with children**: {stats['problems_with_children']}",
            f"- **Root problems**: {stats['root_problems']}",
            f"- **Leaf problems**: {stats['leaf_problems']}",
            "",
            "## Generation Analysis",
            "",
            f"- **Maximum generation depth**: {stats['max_generation']}",
            f"- **Average generation**: {stats['average_generation']}",
            "",
            "## Family Size Analysis",
            "",
            f"- **Maximum family size**: {stats['max_family_size']}",
            f"- **Average family size**: {stats['average_family_size']}",
            "",
            "## Sample Root Problems",
            "",
        ]
        
        for root_id in stats['root_problem_ids']:
            lines.append(f"- `{root_id}`")
        
        lines.extend([
            "",
            "## Sample Leaf Problems",
            "",
        ])
        
        for leaf_id in stats['leaf_problem_ids']:
            lines.append(f"- `{leaf_id}`")
        
        return "\n".join(lines)