"""
Problem-related test fixtures for Maya test suite.
"""

import pytest
from typing import Dict, Any
from datetime import datetime


@pytest.fixture
def sample_problem_data() -> Dict[str, Any]:
    """Provide sample problem data for testing."""
    return {
        'problem_id': 'phy_001',
        'type': 'canonical',
        'subject': 'physics',
        'chapter': 'Mechanics',
        'topics': ['Force', 'Motion'],
        'difficulty': 2,
        'tags': ['conceptual', 'derivation'],
        'created_at': datetime.now().isoformat(),
        'created_by': 'test@example.com',
        'status': 'draft'
    }


@pytest.fixture
def sample_canonical_problem() -> Dict[str, Any]:
    """Provide sample canonical problem data."""
    return {
        'problem_id': 'phy_mechanics_001',
        'type': 'canonical',
        'subject': 'physics',
        'chapter': 'Classical Mechanics',
        'topics': ['Newton\'s Laws', 'Force Analysis'],
        'difficulty': 3,
        'tags': ['analytical', 'problem-solving'],
        'latex_content': r"""
\begin{problem}
A block of mass $m = 5.0$ kg is placed on a frictionless inclined plane 
that makes an angle $\theta = 30°$ with the horizontal. Find the acceleration 
of the block down the plane.
\end{problem}

\begin{solution}
The forces acting on the block are:
\begin{itemize}
\item Weight: $mg$ (vertically downward)
\item Normal force: $N$ (perpendicular to the plane)
\end{itemize}

Resolving the weight into components:
\begin{align}
mg_{\parallel} &= mg \sin \theta \\
mg_{\perp} &= mg \cos \theta
\end{align}

Since there's no acceleration perpendicular to the plane:
$$N = mg \cos \theta$$

The net force down the plane is:
$$F_{net} = mg \sin \theta$$

Using Newton's second law:
$$ma = mg \sin \theta$$
$$a = g \sin \theta = 9.8 \times \sin(30°) = 4.9 \text{ m/s}^2$$
\end{solution}
        """,
        'created_at': datetime.now().isoformat(),
        'created_by': 'test@example.com',
        'status': 'approved'
    }


@pytest.fixture
def sample_derived_problem() -> Dict[str, Any]:
    """Provide sample derived problem data."""
    return {
        'problem_id': 'phy_mechanics_001_mcq_single',
        'type': 'derived',
        'parent_id': 'phy_mechanics_001',
        'derived_type': 'mcq_single',
        'subject': 'physics',
        'chapter': 'Classical Mechanics',
        'topics': ['Newton\'s Laws', 'Force Analysis'],
        'difficulty': 2,
        'tags': ['multiple-choice', 'conceptual'],
        'latex_content': r"""
\begin{problem}
A block of mass $m = 5.0$ kg is placed on a frictionless inclined plane 
that makes an angle $\theta = 30°$ with the horizontal. What is the 
acceleration of the block down the plane?

\begin{choices}
\choice $2.45 \text{ m/s}^2$
\choice $4.9 \text{ m/s}^2$ \correct
\choice $8.5 \text{ m/s}^2$
\choice $9.8 \text{ m/s}^2$
\end{choices}
\end{problem}
        """,
        'generation_model': 'gpt-4',
        'generation_timestamp': datetime.now().isoformat(),
        'created_at': datetime.now().isoformat(),
        'created_by': 'ai-assistant',
        'status': 'generated'
    }


@pytest.fixture
def sample_variant_problem() -> Dict[str, Any]:
    """Provide sample variant problem data."""
    return {
        'problem_id': 'phy_mechanics_001_var_001',
        'type': 'variant',
        'parent_id': 'phy_mechanics_001',
        'variant_strategy': 'numerical',
        'subject': 'physics',
        'chapter': 'Classical Mechanics',
        'topics': ['Newton\'s Laws', 'Force Analysis'],
        'difficulty': 3,
        'tags': ['analytical', 'problem-solving', 'variant'],
        'latex_content': r"""
\begin{problem}
A block of mass $m = 8.0$ kg is placed on a frictionless inclined plane 
that makes an angle $\theta = 45°$ with the horizontal. Find the acceleration 
of the block down the plane.
\end{problem}

\begin{solution}
The forces acting on the block are:
\begin{itemize}
\item Weight: $mg$ (vertically downward)
\item Normal force: $N$ (perpendicular to the plane)
\end{itemize}

Resolving the weight into components:
\begin{align}
mg_{\parallel} &= mg \sin \theta \\
mg_{\perp} &= mg \cos \theta
\end{align}

Since there's no acceleration perpendicular to the plane:
$$N = mg \cos \theta$$

The net force down the plane is:
$$F_{net} = mg \sin \theta$$

Using Newton's second law:
$$ma = mg \sin \theta$$
$$a = g \sin \theta = 9.8 \times \sin(45°) = 6.93 \text{ m/s}^2$$
\end{solution}
        """,
        'generation_model': 'gpt-4',
        'generation_timestamp': datetime.now().isoformat(),
        'created_at': datetime.now().isoformat(),
        'created_by': 'ai-assistant',
        'status': 'generated'
    }