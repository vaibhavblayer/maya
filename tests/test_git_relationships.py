"""
Tests for Git-based relationship management.
"""

import pytest
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch

from maya.core.git_relationships import (
    GitRelationshipTracker,
    ProblemRelationship,
    RelationshipNode
)
from maya.core.git_integration import GitRepository
from maya.core.git_schemas import (
    RelationshipType,
    ProblemStatus,
    VariantStrategy,
    ParentRelationshipMetadata,
    GitProblemSchema
)
from maya.core.schemas import ProblemFormType


@pytest.fixture
def temp_git_repo(tmp_path):
    """Create a temporary Git repository for testing."""
    repo_path = tmp_path / "test_repo"
    repo_path.mkdir()
    
    # Create basic directory structure
    (repo_path / "canonical").mkdir()
    (repo_path / "derived").mkdir()
    (repo_path / "variants").mkdir()
    (repo_path / ".maya").mkdir()
    
    # Create a mock Git repository
    git_repo = Mock(spec=GitRepository)
    git_repo.path = repo_path
    
    return git_repo


@pytest.fixture
def relationship_tracker(temp_git_repo):
    """Create a GitRelationshipTracker instance for testing."""
    return GitRelationshipTracker(temp_git_repo)


@pytest.fixture
def sample_canonical_problem(temp_git_repo):
    """Create a sample canonical problem for testing."""
    problem_id = "phy_001"
    problem_dir = temp_git_repo.path / "canonical" / problem_id
    problem_dir.mkdir()
    
    # Create minimal metadata.yaml
    metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: physics
difficulty: 2
created_at: "2024-01-01T00:00:00"
"""
    with open(problem_dir / "metadata.yaml", 'w') as f:
        f.write(metadata_content)
    
    # Create minimal problem.tex
    with open(problem_dir / "problem.tex", 'w') as f:
        f.write("% Sample problem content")
    
    return problem_id


@pytest.fixture
def sample_derived_problem(temp_git_repo, sample_canonical_problem):
    """Create a sample derived problem for testing."""
    parent_id = sample_canonical_problem
    derived_id = f"{parent_id}_mcq_single"
    problem_dir = temp_git_repo.path / "derived" / derived_id
    problem_dir.mkdir()
    
    # Create parent.yaml
    parent_metadata = ParentRelationshipMetadata(
        parent_id=parent_id,
        relationship_type=RelationshipType.DERIVED,
        derived_type=ProblemFormType.MCQ_SINGLE,
        status=ProblemStatus.DRAFT
    )
    
    with open(problem_dir / "parent.yaml", 'w') as f:
        f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
    
    # Create minimal metadata.yaml
    metadata_content = f"""problem_id: {derived_id}
type: derived
subject: physics
difficulty: 2
created_at: "2024-01-01T00:00:00"
"""
    with open(problem_dir / "metadata.yaml", 'w') as f:
        f.write(metadata_content)
    
    # Create minimal problem.tex
    with open(problem_dir / "problem.tex", 'w') as f:
        f.write("% Sample derived problem content")
    
    return derived_id


class TestGitRelationshipTracker:
    """Test cases for GitRelationshipTracker."""
    
    def test_init(self, temp_git_repo):
        """Test GitRelationshipTracker initialization."""
        tracker = GitRelationshipTracker(temp_git_repo)
        
        assert tracker.git_repo == temp_git_repo
        assert tracker.repo_root == temp_git_repo.path
        assert tracker._relationship_cache is None
        assert tracker._last_cache_update is None
    
    def test_track_derived_relationship(self, relationship_tracker, sample_canonical_problem, temp_git_repo):
        """Test tracking a derived problem relationship."""
        parent_id = sample_canonical_problem
        child_id = f"{parent_id}_mcq_single"
        
        # Create derived problem directory
        child_dir = temp_git_repo.path / "derived" / child_id
        child_dir.mkdir()
        
        # Track the relationship
        relationship = relationship_tracker.track_parent_child_relationship(
            parent_id=parent_id,
            child_id=child_id,
            relationship_type=RelationshipType.DERIVED,
            derived_type=ProblemFormType.MCQ_SINGLE
        )
        
        # Verify relationship object
        assert relationship.parent_id == parent_id
        assert relationship.child_id == child_id
        assert relationship.relationship_type == RelationshipType.DERIVED
        assert relationship.derived_type == ProblemFormType.MCQ_SINGLE
        assert relationship.created_at is not None
        
        # Verify parent.yaml file was created
        parent_file = child_dir / "parent.yaml"
        assert parent_file.exists()
        
        # Verify parent.yaml content
        with open(parent_file, 'r') as f:
            parent_metadata = GitProblemSchema.deserialize_parent_metadata(f.read())
        
        assert parent_metadata.parent_id == parent_id
        assert parent_metadata.relationship_type == RelationshipType.DERIVED
        assert parent_metadata.derived_type == ProblemFormType.MCQ_SINGLE
    
    def test_track_variant_relationship(self, relationship_tracker, sample_canonical_problem, temp_git_repo):
        """Test tracking a variant problem relationship."""
        parent_id = sample_canonical_problem
        child_id = f"{parent_id}_var_001"
        
        # Create variant problem directory
        child_dir = temp_git_repo.path / "variants" / child_id
        child_dir.mkdir()
        
        # Track the relationship
        relationship = relationship_tracker.track_parent_child_relationship(
            parent_id=parent_id,
            child_id=child_id,
            relationship_type=RelationshipType.VARIANT,
            variant_strategy=VariantStrategy.NUMERICAL,
            variant_number=1
        )
        
        # Verify relationship object
        assert relationship.parent_id == parent_id
        assert relationship.child_id == child_id
        assert relationship.relationship_type == RelationshipType.VARIANT
        assert relationship.variant_strategy == VariantStrategy.NUMERICAL
        assert relationship.variant_number == 1
        
        # Verify parent.yaml file was created
        parent_file = child_dir / "parent.yaml"
        assert parent_file.exists()
        
        # Verify parent.yaml content
        with open(parent_file, 'r') as f:
            parent_metadata = GitProblemSchema.deserialize_parent_metadata(f.read())
        
        assert parent_metadata.parent_id == parent_id
        assert parent_metadata.relationship_type == RelationshipType.VARIANT
        assert parent_metadata.variant_strategy == VariantStrategy.NUMERICAL
        assert parent_metadata.variant_number == 1
    
    def test_track_relationship_invalid_parameters(self, relationship_tracker, sample_canonical_problem):
        """Test tracking relationship with invalid parameters."""
        parent_id = sample_canonical_problem
        child_id = f"{parent_id}_mcq_single"
        
        # Test derived relationship without derived_type
        with pytest.raises(ValueError, match="derived_type must be provided"):
            relationship_tracker.track_parent_child_relationship(
                parent_id=parent_id,
                child_id=child_id,
                relationship_type=RelationshipType.DERIVED
            )
        
        # Test variant relationship without variant_strategy
        with pytest.raises(ValueError, match="variant_strategy must be provided"):
            relationship_tracker.track_parent_child_relationship(
                parent_id=parent_id,
                child_id=child_id,
                relationship_type=RelationshipType.VARIANT
            )
    
    def test_track_relationship_nonexistent_parent(self, relationship_tracker):
        """Test tracking relationship with nonexistent parent."""
        parent_id = "nonexistent_001"
        child_id = f"{parent_id}_mcq_single"
        
        with pytest.raises(ValueError, match="Parent problem does not exist"):
            relationship_tracker.track_parent_child_relationship(
                parent_id=parent_id,
                child_id=child_id,
                relationship_type=RelationshipType.DERIVED,
                derived_type=ProblemFormType.MCQ_SINGLE
            )
    
    def test_get_children(self, relationship_tracker, sample_canonical_problem, sample_derived_problem):
        """Test getting children of a parent problem."""
        parent_id = sample_canonical_problem
        
        # Get children
        children = relationship_tracker.get_children(parent_id)
        
        # Should find the derived problem
        assert len(children) == 1
        assert children[0].parent_id == parent_id
        assert children[0].child_id == sample_derived_problem
        assert children[0].relationship_type == RelationshipType.DERIVED
        assert children[0].derived_type == ProblemFormType.MCQ_SINGLE
    
    def test_get_parent(self, relationship_tracker, sample_canonical_problem, sample_derived_problem):
        """Test getting parent of a child problem."""
        child_id = sample_derived_problem
        
        # Get parent
        parent_relationship = relationship_tracker.get_parent(child_id)
        
        # Should find the canonical problem as parent
        assert parent_relationship is not None
        assert parent_relationship.parent_id == sample_canonical_problem
        assert parent_relationship.child_id == child_id
        assert parent_relationship.relationship_type == RelationshipType.DERIVED
        assert parent_relationship.derived_type == ProblemFormType.MCQ_SINGLE
    
    def test_get_parent_nonexistent_child(self, relationship_tracker):
        """Test getting parent of nonexistent child."""
        child_id = "nonexistent_mcq_single"
        
        parent_relationship = relationship_tracker.get_parent(child_id)
        assert parent_relationship is None
    
    def test_get_ancestors(self, relationship_tracker, temp_git_repo):
        """Test getting ancestors of a problem."""
        # Create a chain: canonical -> derived -> variant
        canonical_id = "phy_001"
        derived_id = f"{canonical_id}_mcq_single"
        variant_id = f"{derived_id}_var_001"
        
        # Create canonical problem
        canonical_dir = temp_git_repo.path / "canonical" / canonical_id
        canonical_dir.mkdir()
        with open(canonical_dir / "metadata.yaml", 'w') as f:
            f.write(f"problem_id: {canonical_id}\nsubject: physics\ndifficulty: 2\n")
        with open(canonical_dir / "problem.tex", 'w') as f:
            f.write("% Canonical problem")
        
        # Create derived problem
        derived_dir = temp_git_repo.path / "derived" / derived_id
        derived_dir.mkdir()
        
        derived_parent_metadata = ParentRelationshipMetadata(
            parent_id=canonical_id,
            relationship_type=RelationshipType.DERIVED,
            derived_type=ProblemFormType.MCQ_SINGLE
        )
        with open(derived_dir / "parent.yaml", 'w') as f:
            f.write(GitProblemSchema.serialize_parent_metadata(derived_parent_metadata))
        with open(derived_dir / "metadata.yaml", 'w') as f:
            f.write(f"problem_id: {derived_id}\nsubject: physics\ndifficulty: 2\n")
        with open(derived_dir / "problem.tex", 'w') as f:
            f.write("% Derived problem")
        
        # Create variant problem
        variant_dir = temp_git_repo.path / "variants" / variant_id
        variant_dir.mkdir()
        
        variant_parent_metadata = ParentRelationshipMetadata(
            parent_id=derived_id,
            relationship_type=RelationshipType.VARIANT,
            variant_strategy=VariantStrategy.NUMERICAL,
            variant_number=1
        )
        with open(variant_dir / "parent.yaml", 'w') as f:
            f.write(GitProblemSchema.serialize_parent_metadata(variant_parent_metadata))
        with open(variant_dir / "metadata.yaml", 'w') as f:
            f.write(f"problem_id: {variant_id}\nsubject: physics\ndifficulty: 2\n")
        with open(variant_dir / "problem.tex", 'w') as f:
            f.write("% Variant problem")
        
        # Test getting ancestors of variant
        ancestors = relationship_tracker.get_ancestors(variant_id)
        assert ancestors == [derived_id, canonical_id]
        
        # Test getting ancestors of derived
        ancestors = relationship_tracker.get_ancestors(derived_id)
        assert ancestors == [canonical_id]
        
        # Test getting ancestors of canonical (should be empty)
        ancestors = relationship_tracker.get_ancestors(canonical_id)
        assert ancestors == []
    
    def test_get_descendants(self, relationship_tracker, sample_canonical_problem, sample_derived_problem):
        """Test getting descendants of a problem."""
        parent_id = sample_canonical_problem
        
        # Get descendants
        descendants = relationship_tracker.get_descendants(parent_id)
        
        # Should find the derived problem
        assert sample_derived_problem in descendants
    
    def test_get_siblings(self, relationship_tracker, temp_git_repo, sample_canonical_problem):
        """Test getting siblings of a problem."""
        parent_id = sample_canonical_problem
        
        # Create two derived problems (siblings)
        derived_id_1 = f"{parent_id}_mcq_single"
        derived_id_2 = f"{parent_id}_integer_type"
        
        for derived_id, derived_type in [(derived_id_1, ProblemFormType.MCQ_SINGLE), 
                                       (derived_id_2, ProblemFormType.INTEGER)]:
            derived_dir = temp_git_repo.path / "derived" / derived_id
            derived_dir.mkdir()
            
            parent_metadata = ParentRelationshipMetadata(
                parent_id=parent_id,
                relationship_type=RelationshipType.DERIVED,
                derived_type=derived_type
            )
            with open(derived_dir / "parent.yaml", 'w') as f:
                f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
            with open(derived_dir / "metadata.yaml", 'w') as f:
                f.write(f"problem_id: {derived_id}\nsubject: physics\ndifficulty: 2\n")
            with open(derived_dir / "problem.tex", 'w') as f:
                f.write("% Derived problem")
        
        # Get siblings of first derived problem
        siblings = relationship_tracker.get_siblings(derived_id_1)
        assert derived_id_2 in siblings
        assert derived_id_1 not in siblings  # Should not include itself
        
        # Get siblings of second derived problem
        siblings = relationship_tracker.get_siblings(derived_id_2)
        assert derived_id_1 in siblings
        assert derived_id_2 not in siblings  # Should not include itself
    
    def test_update_relationship_status(self, relationship_tracker, sample_canonical_problem, sample_derived_problem):
        """Test updating relationship status."""
        child_id = sample_derived_problem
        new_status = ProblemStatus.APPROVED
        review_notes = "Looks good!"
        
        # Update status
        success = relationship_tracker.update_relationship_status(
            child_id=child_id,
            new_status=new_status,
            review_notes=review_notes
        )
        
        assert success is True
        
        # Verify the update
        parent_relationship = relationship_tracker.get_parent(child_id)
        assert parent_relationship.status == new_status
        
        # Verify review notes in the file
        child_dir = relationship_tracker._find_problem_directory(child_id)
        parent_file = child_dir / "parent.yaml"
        with open(parent_file, 'r') as f:
            parent_metadata = GitProblemSchema.deserialize_parent_metadata(f.read())
        assert parent_metadata.review_notes == review_notes
    
    def test_remove_relationship(self, relationship_tracker, sample_canonical_problem, sample_derived_problem):
        """Test removing a relationship."""
        child_id = sample_derived_problem
        
        # Verify relationship exists
        parent_relationship = relationship_tracker.get_parent(child_id)
        assert parent_relationship is not None
        
        # Remove relationship
        success = relationship_tracker.remove_relationship(child_id)
        assert success is True
        
        # Verify relationship is gone
        parent_relationship = relationship_tracker.get_parent(child_id)
        assert parent_relationship is None
        
        # Verify parent.yaml file is gone
        child_dir = relationship_tracker._find_problem_directory(child_id)
        parent_file = child_dir / "parent.yaml"
        assert not parent_file.exists()


class TestProblemRelationship:
    """Test cases for ProblemRelationship dataclass."""
    
    def test_create_derived_relationship(self):
        """Test creating a derived problem relationship."""
        relationship = ProblemRelationship(
            parent_id="phy_001",
            child_id="phy_001_mcq_single",
            relationship_type=RelationshipType.DERIVED,
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=ProblemStatus.DRAFT,
            created_at=datetime.utcnow()
        )
        
        assert relationship.parent_id == "phy_001"
        assert relationship.child_id == "phy_001_mcq_single"
        assert relationship.relationship_type == RelationshipType.DERIVED
        assert relationship.derived_type == ProblemFormType.MCQ_SINGLE
        assert relationship.variant_strategy is None
        assert relationship.variant_number is None
        assert relationship.status == ProblemStatus.DRAFT
        assert relationship.created_at is not None
    
    def test_create_variant_relationship(self):
        """Test creating a variant problem relationship."""
        relationship = ProblemRelationship(
            parent_id="phy_001",
            child_id="phy_001_var_001",
            relationship_type=RelationshipType.VARIANT,
            variant_strategy=VariantStrategy.NUMERICAL,
            variant_number=1,
            status=ProblemStatus.DRAFT,
            created_at=datetime.utcnow()
        )
        
        assert relationship.parent_id == "phy_001"
        assert relationship.child_id == "phy_001_var_001"
        assert relationship.relationship_type == RelationshipType.VARIANT
        assert relationship.derived_type is None
        assert relationship.variant_strategy == VariantStrategy.NUMERICAL
        assert relationship.variant_number == 1
        assert relationship.status == ProblemStatus.DRAFT
        assert relationship.created_at is not None


class TestRelationshipNode:
    """Test cases for RelationshipNode dataclass."""
    
    def test_create_node(self):
        """Test creating a relationship node."""
        node = RelationshipNode(
            problem_id="phy_001",
            problem_type="canonical",
            parent_id=None,
            children=["phy_001_mcq_single", "phy_001_var_001"],
            metadata={"subject": "physics"}
        )
        
        assert node.problem_id == "phy_001"
        assert node.problem_type == "canonical"
        assert node.parent_id is None
        assert node.children == ["phy_001_mcq_single", "phy_001_var_001"]
        assert node.metadata == {"subject": "physics"}
    
    def test_create_node_with_defaults(self):
        """Test creating a relationship node with default values."""
        node = RelationshipNode(
            problem_id="phy_001",
            problem_type="canonical"
        )
        
        assert node.problem_id == "phy_001"
        assert node.problem_type == "canonical"
        assert node.parent_id is None
        assert node.children == []  # Should be initialized as empty list
        assert node.metadata is None


class TestGitRelationshipGraph:
    """Test cases for GitRelationshipGraph."""
    
    @pytest.fixture
    def relationship_graph(self, relationship_tracker):
        """Create a GitRelationshipGraph instance for testing."""
        from maya.core.git_relationships import GitRelationshipGraph
        return GitRelationshipGraph(relationship_tracker)
    
    @pytest.fixture
    def complex_problem_hierarchy(self, temp_git_repo):
        """Create a complex problem hierarchy for testing graph traversal."""
        # Create canonical problem
        canonical_id = "phy_001"
        canonical_dir = temp_git_repo.path / "canonical" / canonical_id
        canonical_dir.mkdir()
        with open(canonical_dir / "metadata.yaml", 'w') as f:
            f.write(f"problem_id: {canonical_id}\nsubject: physics\ndifficulty: 2\n")
        with open(canonical_dir / "problem.tex", 'w') as f:
            f.write("% Canonical problem")
        
        # Create derived problems
        derived_problems = [
            (f"{canonical_id}_mcq_single", ProblemFormType.MCQ_SINGLE),
            (f"{canonical_id}_integer_type", ProblemFormType.INTEGER)
        ]
        
        for derived_id, derived_type in derived_problems:
            derived_dir = temp_git_repo.path / "derived" / derived_id
            derived_dir.mkdir()
            
            parent_metadata = ParentRelationshipMetadata(
                parent_id=canonical_id,
                relationship_type=RelationshipType.DERIVED,
                derived_type=derived_type
            )
            with open(derived_dir / "parent.yaml", 'w') as f:
                f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
            with open(derived_dir / "metadata.yaml", 'w') as f:
                f.write(f"problem_id: {derived_id}\nsubject: physics\ndifficulty: 2\n")
            with open(derived_dir / "problem.tex", 'w') as f:
                f.write("% Derived problem")
        
        # Create variant problems for the first derived problem
        base_derived_id = derived_problems[0][0]
        variant_problems = [
            f"{base_derived_id}_var_001",
            f"{base_derived_id}_var_002"
        ]
        
        for i, variant_id in enumerate(variant_problems, 1):
            variant_dir = temp_git_repo.path / "variants" / variant_id
            variant_dir.mkdir()
            
            parent_metadata = ParentRelationshipMetadata(
                parent_id=base_derived_id,
                relationship_type=RelationshipType.VARIANT,
                variant_strategy=VariantStrategy.NUMERICAL,
                variant_number=i
            )
            with open(variant_dir / "parent.yaml", 'w') as f:
                f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
            with open(variant_dir / "metadata.yaml", 'w') as f:
                f.write(f"problem_id: {variant_id}\nsubject: physics\ndifficulty: 2\n")
            with open(variant_dir / "problem.tex", 'w') as f:
                f.write("% Variant problem")
        
        return {
            'canonical': canonical_id,
            'derived': [d[0] for d in derived_problems],
            'variants': variant_problems
        }
    
    def test_build_graph(self, relationship_graph, complex_problem_hierarchy):
        """Test building the relationship graph."""
        graph = relationship_graph.build_graph()
        
        # Check that all problems are in the graph
        canonical_id = complex_problem_hierarchy['canonical']
        derived_ids = complex_problem_hierarchy['derived']
        variant_ids = complex_problem_hierarchy['variants']
        
        assert canonical_id in graph
        for derived_id in derived_ids:
            assert derived_id in graph
        for variant_id in variant_ids:
            assert variant_id in graph
        
        # Check node types
        assert graph[canonical_id].problem_type == "canonical"
        for derived_id in derived_ids:
            assert graph[derived_id].problem_type == "derived"
        for variant_id in variant_ids:
            assert graph[variant_id].problem_type == "variant"
        
        # Check relationships
        canonical_node = graph[canonical_id]
        assert canonical_node.parent_id is None  # Root node
        assert len(canonical_node.children) == 2  # Two derived problems
        
        # Check derived problem relationships
        first_derived_id = derived_ids[0]
        first_derived_node = graph[first_derived_id]
        assert first_derived_node.parent_id == canonical_id
        assert len(first_derived_node.children) == 2  # Two variants
    
    def test_get_relationship_path(self, relationship_graph, complex_problem_hierarchy):
        """Test finding paths between problems."""
        canonical_id = complex_problem_hierarchy['canonical']
        variant_id = complex_problem_hierarchy['variants'][0]
        
        # Find path from canonical to variant
        path = relationship_graph.get_relationship_path(canonical_id, variant_id)
        assert path is not None
        assert path[0] == canonical_id
        assert path[-1] == variant_id
        assert len(path) == 3  # canonical -> derived -> variant
        
        # Find path from variant to canonical (reverse)
        reverse_path = relationship_graph.get_relationship_path(variant_id, canonical_id)
        assert reverse_path is not None
        assert reverse_path[0] == variant_id
        assert reverse_path[-1] == canonical_id
        
        # Test non-existent path
        non_path = relationship_graph.get_relationship_path(canonical_id, "nonexistent_001")
        assert non_path is None
    
    def test_get_common_ancestor(self, relationship_graph, complex_problem_hierarchy):
        """Test finding common ancestors."""
        canonical_id = complex_problem_hierarchy['canonical']
        variant_ids = complex_problem_hierarchy['variants']
        
        # Common ancestor of two variants should be their derived parent
        common_ancestor = relationship_graph.get_common_ancestor(variant_ids[0], variant_ids[1])
        assert common_ancestor == complex_problem_hierarchy['derived'][0]
        
        # Common ancestor of derived and variant should be the canonical
        derived_id = complex_problem_hierarchy['derived'][1]
        variant_id = variant_ids[0]
        common_ancestor = relationship_graph.get_common_ancestor(derived_id, variant_id)
        assert common_ancestor == canonical_id
    
    def test_get_subtree(self, relationship_graph, complex_problem_hierarchy):
        """Test getting subtrees."""
        canonical_id = complex_problem_hierarchy['canonical']
        
        # Get full subtree from canonical
        subtree = relationship_graph.get_subtree(canonical_id)
        
        # Should include all problems
        expected_count = 1 + len(complex_problem_hierarchy['derived']) + len(complex_problem_hierarchy['variants'])
        assert len(subtree) == expected_count
        
        # Test with depth limit
        subtree_depth_1 = relationship_graph.get_subtree(canonical_id, max_depth=1)
        # Should include canonical + derived problems only
        expected_count_depth_1 = 1 + len(complex_problem_hierarchy['derived'])
        assert len(subtree_depth_1) == expected_count_depth_1
    
    def test_get_problem_lineage(self, relationship_graph, complex_problem_hierarchy):
        """Test getting problem lineage information."""
        variant_id = complex_problem_hierarchy['variants'][0]
        
        lineage = relationship_graph.get_problem_lineage(variant_id)
        
        assert lineage['problem_id'] == variant_id
        assert lineage['problem_type'] == "variant"
        assert lineage['generation'] == 2  # canonical -> derived -> variant
        assert lineage['root_ancestor'] == complex_problem_hierarchy['canonical']
        assert lineage['immediate_parent'] == complex_problem_hierarchy['derived'][0]
        assert len(lineage['ancestors']) == 2
        assert len(lineage['siblings']) == 1  # One other variant
    
    def test_find_problems_by_criteria(self, relationship_graph, complex_problem_hierarchy):
        """Test finding problems by various criteria."""
        # Find all canonical problems
        canonical_problems = relationship_graph.find_problems_by_criteria(problem_type="canonical")
        assert complex_problem_hierarchy['canonical'] in canonical_problems
        
        # Find all problems with no parents (roots)
        root_problems = relationship_graph.find_problems_by_criteria(has_parent=False)
        assert complex_problem_hierarchy['canonical'] in root_problems
        assert len(root_problems) == 1
        
        # Find all problems with children
        problems_with_children = relationship_graph.find_problems_by_criteria(has_children=True)
        assert complex_problem_hierarchy['canonical'] in problems_with_children
        assert complex_problem_hierarchy['derived'][0] in problems_with_children
        
        # Find problems at generation 2 (variants)
        generation_2_problems = relationship_graph.find_problems_by_criteria(generation=2)
        for variant_id in complex_problem_hierarchy['variants']:
            assert variant_id in generation_2_problems
    
    def test_get_graph_statistics(self, relationship_graph, complex_problem_hierarchy):
        """Test getting graph statistics."""
        stats = relationship_graph.get_graph_statistics()
        
        assert stats['total_problems'] == 5  # 1 canonical + 2 derived + 2 variants
        assert stats['canonical_problems'] == 1
        assert stats['derived_problems'] == 2
        assert stats['variant_problems'] == 2
        assert stats['root_problems'] == 1
        assert stats['max_generation'] == 2
        assert stats['problems_with_parents'] == 4  # All except canonical
        assert stats['problems_with_children'] == 2  # Canonical and first derived
    
    def test_visualize_graph_text(self, relationship_graph, complex_problem_hierarchy):
        """Test text visualization of the graph."""
        text_graph = relationship_graph.visualize_graph("text")
        
        assert "Relationship Graph:" in text_graph
        assert complex_problem_hierarchy['canonical'] in text_graph
        
        # Check that the hierarchy is represented
        lines = text_graph.split('\n')
        canonical_line = next((line for line in lines if complex_problem_hierarchy['canonical'] in line), None)
        assert canonical_line is not None
        assert "(canonical)" in canonical_line
    
    def test_visualize_graph_dot(self, relationship_graph, complex_problem_hierarchy):
        """Test DOT format visualization of the graph."""
        dot_graph = relationship_graph.visualize_graph("dot")
        
        assert "digraph ProblemRelationships" in dot_graph
        assert complex_problem_hierarchy['canonical'] in dot_graph
        
        # Check for node styling
        assert "lightblue" in dot_graph  # Canonical problems
        assert "lightgreen" in dot_graph  # Derived problems
        assert "lightyellow" in dot_graph  # Variant problems
        
        # Check for edges
        assert "->" in dot_graph


class TestGitRelationshipValidator:
    """Test cases for GitRelationshipValidator."""
    
    @pytest.fixture
    def relationship_validator(self, relationship_tracker):
        """Create a GitRelationshipValidator instance for testing."""
        from maya.core.git_relationships import GitRelationshipValidator
        return GitRelationshipValidator(relationship_tracker)
    
    @pytest.fixture
    def problem_with_issues(self, temp_git_repo):
        """Create a problem with various validation issues for testing."""
        problem_id = "phy_002_mcq_single"
        problem_dir = temp_git_repo.path / "derived" / problem_id
        problem_dir.mkdir()
        
        # Create parent.yaml with non-existent parent
        parent_metadata = ParentRelationshipMetadata(
            parent_id="nonexistent_001",  # This parent doesn't exist
            relationship_type=RelationshipType.DERIVED,
            derived_type=ProblemFormType.MCQ_SINGLE
        )
        with open(problem_dir / "parent.yaml", 'w') as f:
            f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
        
        # Create metadata.yaml with mismatched problem_id (but valid format)
        metadata_content = f"""problem_id: phy_999
type: derived
subject: physics
difficulty: 2
created_at: "2024-01-01T00:00:00"
"""
        with open(problem_dir / "metadata.yaml", 'w') as f:
            f.write(metadata_content)
        
        # Create minimal problem.tex
        with open(problem_dir / "problem.tex", 'w') as f:
            f.write("% Problem with issues")
        
        return problem_id
    
    def test_validate_problem_relationships_valid(self, relationship_validator, sample_canonical_problem, sample_derived_problem):
        """Test validation of a valid problem."""
        errors = relationship_validator.validate_problem_relationships(sample_derived_problem)
        
        # Should have no errors for a properly set up problem
        assert len(errors) == 0
    
    def test_validate_problem_relationships_with_issues(self, relationship_validator, problem_with_issues):
        """Test validation of a problem with issues."""
        errors = relationship_validator.validate_problem_relationships(problem_with_issues)
        
        # Should find multiple errors
        assert len(errors) > 0
        
        # Check for specific error types
        error_text = " ".join(errors)
        assert "Parent problem does not exist" in error_text
        assert "does not match directory name" in error_text
    
    def test_validate_problem_relationships_nonexistent(self, relationship_validator):
        """Test validation of non-existent problem."""
        errors = relationship_validator.validate_problem_relationships("nonexistent_001")
        
        assert len(errors) == 1
        assert "Problem directory not found" in errors[0]
    
    def test_validate_all_relationships(self, relationship_validator, sample_canonical_problem, sample_derived_problem, problem_with_issues):
        """Test validation of all relationships in repository."""
        validation_results = relationship_validator.validate_all_relationships()
        
        # Should find issues with the problem_with_issues
        assert problem_with_issues in validation_results
        assert len(validation_results[problem_with_issues]) > 0
        
        # Should not find issues with the valid derived problem
        if sample_derived_problem in validation_results:
            # If it's in results, it should have no errors (empty list)
            assert len(validation_results[sample_derived_problem]) == 0
    
    def test_check_relationship_integrity(self, relationship_validator, sample_canonical_problem, sample_derived_problem):
        """Test relationship integrity check."""
        integrity_report = relationship_validator.check_relationship_integrity()
        
        # Check basic structure
        assert 'total_problems' in integrity_report
        assert 'problems_with_parents' in integrity_report
        assert 'problems_with_children' in integrity_report
        assert 'missing_parents' in integrity_report
        assert 'circular_dependencies' in integrity_report
        
        # Should have at least 2 problems (canonical + derived)
        assert integrity_report['total_problems'] >= 2
        
        # Should have at least 1 problem with parent (the derived problem)
        assert integrity_report['problems_with_parents'] >= 1
    
    def test_repair_relationships_dry_run(self, relationship_validator, problem_with_issues):
        """Test relationship repair in dry run mode."""
        repair_report = relationship_validator.repair_relationships(dry_run=True)
        
        # Check basic structure
        assert 'repairs_attempted' in repair_report
        assert 'repairs_successful' in repair_report
        assert 'repairs_failed' in repair_report
        assert 'actions_taken' in repair_report
        assert 'errors' in repair_report
        
        # Should have attempted some repairs
        assert repair_report['repairs_attempted'] > 0
    
    def test_validate_parent_metadata_file_valid(self, relationship_validator, sample_canonical_problem, sample_derived_problem):
        """Test validation of valid parent metadata file."""
        problem_dir = relationship_validator.tracker._find_problem_directory(sample_derived_problem)
        parent_file = problem_dir / "parent.yaml"
        
        errors = relationship_validator._validate_parent_metadata_file(sample_derived_problem, parent_file)
        
        # Should have no errors for valid parent metadata
        assert len(errors) == 0
    
    def test_validate_parent_metadata_file_invalid(self, relationship_validator, temp_git_repo):
        """Test validation of invalid parent metadata file."""
        problem_id = "test_invalid_parent"
        problem_dir = temp_git_repo.path / "derived" / problem_id
        problem_dir.mkdir()
        
        # Create invalid parent.yaml (missing required fields)
        with open(problem_dir / "parent.yaml", 'w') as f:
            f.write("invalid: yaml content\n")
        
        parent_file = problem_dir / "parent.yaml"
        errors = relationship_validator._validate_parent_metadata_file(problem_id, parent_file)
        
        # Should find errors
        assert len(errors) > 0
        assert any("Invalid parent.yaml file" in error for error in errors)
    
    def test_validate_directory_naming_canonical(self, relationship_validator):
        """Test directory naming validation for canonical problems."""
        from pathlib import Path
        
        # Valid canonical directory
        canonical_dir = Path("/repo/canonical/phy_001")
        errors = relationship_validator._validate_directory_naming("phy_001", canonical_dir)
        assert len(errors) == 0
        
        # Invalid canonical directory (looks like variant)
        invalid_dir = Path("/repo/canonical/phy_001_var_001")
        errors = relationship_validator._validate_directory_naming("phy_001_var_001", invalid_dir)
        assert len(errors) > 0
        assert "Invalid canonical problem directory name" in errors[0]
    
    def test_validate_directory_naming_derived(self, relationship_validator):
        """Test directory naming validation for derived problems."""
        from pathlib import Path
        
        # Valid derived directory
        derived_dir = Path("/repo/derived/phy_001_mcq_single")
        errors = relationship_validator._validate_directory_naming("phy_001_mcq_single", derived_dir)
        assert len(errors) == 0
        
        # Invalid derived directory (no underscore)
        invalid_dir = Path("/repo/derived/invalid")
        errors = relationship_validator._validate_directory_naming("invalid", invalid_dir)
        assert len(errors) > 0
        assert "Invalid derived problem directory name" in errors[0]
    
    def test_validate_directory_naming_variant(self, relationship_validator):
        """Test directory naming validation for variant problems."""
        from pathlib import Path
        
        # Valid variant directory
        variant_dir = Path("/repo/variants/phy_001_var_001")
        errors = relationship_validator._validate_directory_naming("phy_001_var_001", variant_dir)
        assert len(errors) == 0
        
        # Invalid variant directory (no _var_)
        invalid_dir = Path("/repo/variants/phy_001_invalid")
        errors = relationship_validator._validate_directory_naming("phy_001_invalid", invalid_dir)
        assert len(errors) > 0
        assert "Invalid variant problem directory name" in errors[0]
        
        # Invalid variant directory (non-numeric variant number)
        invalid_dir2 = Path("/repo/variants/phy_001_var_abc")
        errors = relationship_validator._validate_directory_naming("phy_001_var_abc", invalid_dir2)
        assert len(errors) > 0
        assert "Invalid variant number in directory name" in errors[0]
    
    def test_check_for_orphaned_relationships(self, relationship_validator, temp_git_repo):
        """Test checking for orphaned relationships."""
        # Create a derived problem with non-existent parent
        orphaned_id = "orphaned_derived"
        orphaned_dir = temp_git_repo.path / "derived" / orphaned_id
        orphaned_dir.mkdir()
        
        parent_metadata = ParentRelationshipMetadata(
            parent_id="nonexistent_parent",
            relationship_type=RelationshipType.DERIVED,
            derived_type=ProblemFormType.MCQ_SINGLE
        )
        with open(orphaned_dir / "parent.yaml", 'w') as f:
            f.write(GitProblemSchema.serialize_parent_metadata(parent_metadata))
        
        errors = relationship_validator._check_for_orphaned_relationships()
        
        # Should find the orphaned relationship
        assert len(errors) > 0
        assert any("Orphaned relationship" in error for error in errors)
        assert any("nonexistent_parent" in error for error in errors)
    
    def test_check_for_circular_dependencies_none(self, relationship_validator, sample_canonical_problem, sample_derived_problem):
        """Test checking for circular dependencies when none exist."""
        errors = relationship_validator._check_for_circular_dependencies()
        
        # Should find no circular dependencies in a proper hierarchy
        assert len(errors) == 0
    
    def test_repair_missing_metadata_dry_run(self, relationship_validator, temp_git_repo):
        """Test repairing missing metadata in dry run mode."""
        problem_id = "test_missing_metadata"
        problem_dir = temp_git_repo.path / "canonical" / problem_id
        problem_dir.mkdir()
        
        # Create problem.tex but no metadata.yaml
        with open(problem_dir / "problem.tex", 'w') as f:
            f.write("% Test problem")
        
        success = relationship_validator._repair_missing_metadata(problem_id, dry_run=True)
        
        # Should succeed in dry run
        assert success is True
        
        # Should not actually create the file
        assert not (problem_dir / "metadata.yaml").exists()
    
    def test_repair_missing_metadata_actual(self, relationship_validator, temp_git_repo):
        """Test actually repairing missing metadata."""
        problem_id = "phy_missing_metadata"
        problem_dir = temp_git_repo.path / "canonical" / problem_id
        problem_dir.mkdir()
        
        # Create problem.tex but no metadata.yaml
        with open(problem_dir / "problem.tex", 'w') as f:
            f.write("% Test problem")
        
        success = relationship_validator._repair_missing_metadata(problem_id, dry_run=False)
        
        # Should succeed
        assert success is True
        
        # Should actually create the file
        assert (problem_dir / "metadata.yaml").exists()
        
        # Verify the created metadata is valid
        with open(problem_dir / "metadata.yaml", 'r') as f:
            content = f.read()
        
        from maya.core.git_schemas import GitProblemSchema
        metadata = GitProblemSchema.deserialize_canonical_metadata(content)
        assert metadata.problem_id == problem_id


class TestGitRelationshipReporter:
    """Test cases for GitRelationshipReporter."""
    
    @pytest.fixture
    def relationship_reporter(self, relationship_tracker):
        """Create a GitRelationshipReporter instance for testing."""
        from maya.core.git_relationships import GitRelationshipReporter
        return GitRelationshipReporter(relationship_tracker)
    
    def test_generate_relationship_report_text(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test generating a text format relationship report."""
        report = relationship_reporter.generate_relationship_report("text")
        
        assert "Problem Relationship Report" in report
        assert "Total Problems:" in report
        assert "Canonical:" in report
        assert "Derived:" in report
        assert "Variants:" in report
    
    def test_generate_relationship_report_json(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test generating a JSON format relationship report."""
        import json
        
        report = relationship_reporter.generate_relationship_report("json")
        
        # Should be valid JSON
        data = json.loads(report)
        assert 'total_problems' in data
        assert 'canonical_problems' in data
        assert 'derived_problems' in data
    
    def test_generate_relationship_report_markdown(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test generating a markdown format relationship report."""
        report = relationship_reporter.generate_relationship_report("markdown")
        
        assert "# Problem Relationship Report" in report
        assert "## Overview" in report
        assert "**Total Problems**" in report
        assert "- Canonical:" in report
    
    def test_query_problems_by_relationship_type(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test querying problems by relationship type."""
        results = relationship_reporter.query_problems_by_relationship(
            relationship_type=RelationshipType.DERIVED
        )
        
        # Should find the derived problem
        assert len(results) >= 1
        
        # Check that all results are derived problems
        for result in results:
            assert result['relationship']['relationship_type'] == 'derived'
    
    def test_query_problems_by_parent_id(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test querying problems by parent ID."""
        results = relationship_reporter.query_problems_by_relationship(
            parent_id=sample_canonical_problem
        )
        
        # Should find the derived problem
        assert len(results) >= 1
        
        # Check that all results have the correct parent
        for result in results:
            assert result['relationship']['parent_id'] == sample_canonical_problem
    
    def test_query_problems_by_derived_type(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test querying problems by derived type."""
        results = relationship_reporter.query_problems_by_relationship(
            derived_type=ProblemFormType.MCQ_SINGLE
        )
        
        # Should find the MCQ single derived problem
        assert len(results) >= 1
        
        # Check that all results have the correct derived type
        for result in results:
            assert result['relationship']['derived_type'] == 'mcq_single'
    
    def test_get_family_tree_report(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test generating a family tree report."""
        canonical_id = sample_canonical_problem
        
        family_tree = relationship_reporter.get_family_tree_report(canonical_id)
        
        # Check basic structure
        assert family_tree['root_problem_id'] == canonical_id
        assert 'total_descendants' in family_tree
        assert 'generations' in family_tree
        assert 'problem_details' in family_tree
        assert 'relationship_summary' in family_tree
        
        # Should have at least 1 generation (the root)
        assert len(family_tree['generations']) >= 1
        
        # Should have relationship summary
        assert family_tree['relationship_summary']['total_derived'] >= 0
    
    def test_get_family_tree_report_nonexistent(self, relationship_reporter):
        """Test family tree report for non-existent problem."""
        family_tree = relationship_reporter.get_family_tree_report("nonexistent_001")
        
        assert 'error' in family_tree
        assert 'Problem not found' in family_tree['error']
    
    def test_get_relationship_timeline(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test getting relationship timeline."""
        timeline = relationship_reporter.get_relationship_timeline()
        
        # Should have at least one event (the derived problem creation)
        assert len(timeline) >= 1
        
        # Check event structure
        for event in timeline:
            assert 'timestamp' in event
            assert 'event_type' in event
            assert 'child_problem_id' in event
            assert 'parent_problem_id' in event
            assert 'relationship_type' in event
    
    def test_get_relationship_timeline_filtered(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test getting filtered relationship timeline."""
        timeline = relationship_reporter.get_relationship_timeline(
            problem_id=sample_canonical_problem
        )
        
        # Should include events for the canonical problem's descendants
        assert len(timeline) >= 1
        
        # All events should be related to the canonical problem or its descendants
        for event in timeline:
            assert event['parent_problem_id'] == sample_canonical_problem or \
                   event['child_problem_id'] == sample_canonical_problem
    
    def test_get_relationship_metrics(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test getting relationship metrics."""
        metrics = relationship_reporter.get_relationship_metrics()
        
        # Check basic structure
        assert 'basic_stats' in metrics
        assert 'relationship_distribution' in metrics
        assert 'generation_analysis' in metrics
        assert 'status_distribution' in metrics
        assert 'creation_patterns' in metrics
        
        # Check relationship distribution
        assert 'derived_problems' in metrics['relationship_distribution']
        assert 'variant_problems' in metrics['relationship_distribution']
        
        # Should have some derived problems
        assert len(metrics['relationship_distribution']['derived_problems']) > 0
    
    def test_search_problems_by_content_metadata(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test searching problems by metadata content."""
        results = relationship_reporter.search_problems_by_content(
            search_term="physics",
            search_in=['metadata']
        )
        
        # Should find problems with physics in metadata
        assert len(results) >= 1
        
        # Check match details
        for result in results:
            assert 'match_details' in result
            assert 'metadata' in result['match_details']
    
    def test_search_problems_by_content_latex(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test searching problems by LaTeX content."""
        results = relationship_reporter.search_problems_by_content(
            search_term="problem",  # This should be in the LaTeX content
            search_in=['latex']
        )
        
        # Should find problems with "problem" in LaTeX content
        assert len(results) >= 1
        
        # Check match details
        for result in results:
            assert 'match_details' in result
            assert 'latex' in result['match_details']
    
    def test_search_problems_by_content_with_relationships(self, relationship_reporter, sample_canonical_problem, sample_derived_problem):
        """Test searching problems with relationship information included."""
        results = relationship_reporter.search_problems_by_content(
            search_term="physics",
            search_in=['metadata'],
            include_relationships=True
        )
        
        # Should find problems
        assert len(results) >= 1
        
        # Check that relationship information is included for derived problems
        for result in results:
            if result['problem_type'] != 'canonical':
                assert 'relationship' in result
                assert 'parent_id' in result['relationship']
                assert 'relationship_type' in result['relationship']
    
    def test_get_problem_info(self, relationship_reporter, sample_canonical_problem):
        """Test getting problem information."""
        info = relationship_reporter._get_problem_info(sample_canonical_problem)
        
        assert info['problem_id'] == sample_canonical_problem
        assert info['problem_type'] == 'canonical'
        assert 'directory_path' in info
        assert 'metadata' in info
        
        # Check metadata structure
        metadata = info['metadata']
        assert 'subject' in metadata
        assert 'difficulty' in metadata
        assert 'created_at' in metadata
    
    def test_get_problem_info_nonexistent(self, relationship_reporter):
        """Test getting info for non-existent problem."""
        info = relationship_reporter._get_problem_info("nonexistent_001")
        
        assert info['problem_id'] == "nonexistent_001"
        assert 'error' in info
        assert 'Problem directory not found' in info['error']
    
    def test_get_latex_content(self, relationship_reporter, sample_canonical_problem):
        """Test getting LaTeX content."""
        content = relationship_reporter._get_latex_content(sample_canonical_problem)
        
        assert content is not None
        assert isinstance(content, str)
        assert len(content) > 0
    
    def test_get_latex_content_nonexistent(self, relationship_reporter):
        """Test getting LaTeX content for non-existent problem."""
        content = relationship_reporter._get_latex_content("nonexistent_001")
        
        assert content is None