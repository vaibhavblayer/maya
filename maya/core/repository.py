"""Repository layer for interacting with Maya Git-based storage."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Optional, List, Dict, Any
from pathlib import Path

from maya.core import schemas
from maya.core.storage.git_integration import GitRepository
from maya.core.storage.git_problem_repository import GitProblemRepository, GitProblemNotFoundError


class ProblemNotFoundError(Exception):
    """Raised when a problem cannot be located in the repository."""


class ProblemRepository:
    """High-level Git-based operations for canonical and derived problems."""

    def __init__(self, repo_path: Optional[Path] = None):
        """
        Initialize repository with Git-based storage.
        
        Args:
            repo_path: Path to Git repository. If None, uses current directory.
        """
        if repo_path is None:
            repo_path = Path.cwd()
        
        self.git_repo = GitRepository(repo_path)
        self.git_problem_repo = GitProblemRepository(self.git_repo)

    # ------------------------------------------------------------------
    # Create operations
    # ------------------------------------------------------------------
    def create_problem(self, record: schemas.ProblemRecord) -> Path:
        """Persist a new canonical problem in Git repository."""
        try:
            problem_path = self.git_problem_repo.create_canonical_problem(record)
            return problem_path
        except Exception as e:
            raise ProblemNotFoundError(f"Failed to create problem: {e}") from e

    # ------------------------------------------------------------------
    # Fetch operations
    # ------------------------------------------------------------------
    def get_problem(self, problem_id: str) -> schemas.ProblemRecord:
        """Fetch a problem by ID, returning the canonical Pydantic record."""
        try:
            return self.git_problem_repo.get_canonical_problem(problem_id)
        except GitProblemNotFoundError as exc:
            raise ProblemNotFoundError(problem_id) from exc

    def list_problems(
        self,
        *,
        subject: Optional[schemas.Subject] = None,
        topics: Optional[Iterable[str]] = None,
        difficulty_min: Optional[int] = None,
        difficulty_max: Optional[int] = None,
        limit: Optional[int] = None,
        order: str = "created_at_desc",
        raw: bool = False,
    ):
        """Return problems filtered by optional criteria."""
        # Convert topics to list if provided
        tags = list(topics) if topics else None
        
        # Use Git-based listing with filtering
        problem_dicts = self.git_problem_repo.list_problems(
            problem_type="canonical",
            subject=subject,
            tags=tags,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
            limit=limit,
            order=order
        )
        
        if raw:
            return problem_dicts
        
        # Convert to ProblemRecord objects
        problems = []
        for problem_dict in problem_dicts:
            try:
                problem = self.get_problem(problem_dict["problem_id"])
                problems.append(problem)
            except ProblemNotFoundError:
                continue
        
        return problems

    def count_problems(
        self,
        *,
        subject: Optional[schemas.Subject] = None,
        topics: Optional[Iterable[str]] = None,
        difficulty_min: Optional[int] = None,
        difficulty_max: Optional[int] = None,
    ) -> int:
        """Count problems matching the specified criteria."""
        problems = self.list_problems(
            subject=subject,
            topics=topics,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
            raw=True
        )
        return len(problems)

    # ------------------------------------------------------------------
    # Derived & alternate solution operations
    # ------------------------------------------------------------------
    def add_derived_problem(
        self, problem_id: str, derived_record: schemas.DerivedProblemRecord
    ) -> Path:
        """Add a derived problem to the Git repository."""
        try:
            return self.git_problem_repo.create_derived_problem(problem_id, derived_record)
        except GitProblemNotFoundError as exc:
            raise ProblemNotFoundError(problem_id) from exc

    def add_alternate_solution(
        self, problem_id: str, solution: schemas.AlternateSolution
    ) -> Dict[str, Any]:
        """Add an alternate solution (Git-based implementation placeholder)."""
        # Note: This would need to be implemented in GitProblemRepository
        # For now, return a simple dict representation
        return {
            "problem_id": problem_id,
            "solution_text": solution.solution_text,
            "created_by": solution.created_by,
            "created_at": solution.created_at
        }

    def add_variant_relation(
        self,
        parent_problem_id: str,
        child_problem_id: str,
        relation_type: str,
    ) -> Dict[str, Any]:
        """Add a variant relation (Git-based relationships are handled automatically)."""
        # In Git-based storage, relationships are managed through directory structure
        relationships = self.git_problem_repo.get_problem_relationships(parent_problem_id)
        return {
            "parent_problem_id": parent_problem_id,
            "child_problem_id": child_problem_id,
            "relation_type": relation_type,
            "relationships": relationships
        }

    def next_derived_version(
        self, problem_id: str, derived_type: schemas.ProblemFormType
    ) -> int:
        """Return the next version number for a derived type of a problem."""
        # In Git-based storage, we typically use version 1 for new derived problems
        # More sophisticated versioning could be implemented if needed
        try:
            derived_problems = self.git_problem_repo.list_derived_problems(problem_id)
            existing_versions = [
                d.version for d in derived_problems 
                if d.derived_type == derived_type
            ]
            return max(existing_versions, default=0) + 1
        except GitProblemNotFoundError:
            return 1

    def get_derived_problem(
        self,
        problem_id: str,
        derived_type: schemas.ProblemFormType,
        version: Optional[int] = None,
    ) -> schemas.DerivedProblemRecord:
        """Get a derived problem from Git repository."""
        try:
            return self.git_problem_repo.get_derived_problem(problem_id, derived_type)
        except GitProblemNotFoundError as exc:
            raise ProblemNotFoundError(
                f"Derived problem not found for {problem_id} ({derived_type.value})"
            ) from exc

    def update_derived_status(
        self,
        problem_id: str,
        derived_type: schemas.ProblemFormType,
        status: schemas.DerivedProblemStatus,
        version: Optional[int] = None,
    ) -> int:
        """Update derived problem status (Git-based implementation placeholder)."""
        # Note: This would need to be implemented in GitProblemRepository
        # For now, return version 1 as placeholder
        return 1

    def list_derived_problems(
        self,
        problem_id: str,
        status: Optional[schemas.DerivedProblemStatus] = None
    ) -> List[schemas.DerivedProblemRecord]:
        """Get all derived problems for a canonical problem."""
        try:
            derived_problems = self.git_problem_repo.list_derived_problems(problem_id)
            
            # Filter by status if provided
            if status:
                derived_problems = [
                    d for d in derived_problems 
                    if d.status == status
                ]
            
            return derived_problems
        except GitProblemNotFoundError:
            return []

    # Privileged command helpers -------------------------------------------------
    # Note: Privileged commands are simplified in Git-based storage
    # They could be implemented as Git issues or separate tracking files

    def create_privileged_command(
        self,
        command: schemas.PrivilegedCommandRecord,
    ) -> Dict[str, Any]:
        """Create a privileged command record (simplified Git-based implementation)."""
        return {
            "command_name": command.command_name,
            "payload": command.payload,
            "status": command.status,
            "requested_by": command.requested_by,
            "requested_at": datetime.now(timezone.utc),
            "id": hash(f"{command.command_name}_{command.requested_by}_{datetime.now().isoformat()}")
        }

    def list_privileged_commands(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List privileged commands (simplified implementation)."""
        # In a full implementation, this could read from a privileged_commands.yaml file
        return []

    def get_privileged_command(self, command_id: int) -> Dict[str, Any]:
        """Get a privileged command (simplified implementation)."""
        # In a full implementation, this could read from a privileged_commands.yaml file
        raise ProblemNotFoundError(f"Privileged command {command_id} not found")

    def update_privileged_status(
        self,
        command_id: int,
        status: str,
        *,
        actor: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update privileged command status (simplified implementation)."""
        return {
            "command_id": command_id,
            "status": status,
            "approved_by": actor,
            "approved_at": datetime.now(timezone.utc),
            "result_summary": note
        }

    def mark_privileged_executed(
        self,
        command_id: int,
        *,
        result: Optional[str] = None,
        error: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Mark privileged command as executed (simplified implementation)."""
        return {
            "command_id": command_id,
            "executed_at": datetime.now(timezone.utc),
            "result_summary": result,
            "error_message": error,
            "status": "failed" if error else "executed"
        }


    # ------------------------------------------------------------------
    # Git-based utility methods
    # ------------------------------------------------------------------
    
    def get_repository_statistics(self) -> Dict[str, Any]:
        """Get statistics about the Git repository."""
        return self.git_problem_repo.get_problem_statistics()
    
    def search_problems(
        self,
        query: str,
        search_fields: List[str] = None,
        problem_type: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Search problems by text content."""
        return self.git_problem_repo.search_problems(
            query=query,
            search_fields=search_fields,
            problem_type=problem_type,
            limit=limit
        )
    
    def get_problem_relationships(self, problem_id: str) -> Dict[str, Any]:
        """Get relationship graph for a problem."""
        return self.git_problem_repo.get_problem_relationships(problem_id)
