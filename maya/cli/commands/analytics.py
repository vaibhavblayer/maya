"""Analytics and statistics commands for Maya database."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Any, Optional
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns

from maya.core.db import session_scope
from maya.core import repository, schemas, models

console = Console()


@click.group()
@click.help_option("-h", "--help")
def analytics() -> None:
    """Database analytics and statistics commands.

    Analyze your Maya database with detailed statistics about problems,
    subjects, topics, difficulty distribution, and variants.

    Examples:
        maya analytics overview                    # General statistics
        maya analytics subjects                    # Subject breakdown
        maya analytics topics --subject physics   # Topic analysis
        maya analytics difficulty                  # Difficulty distribution
        maya analytics variants                    # Variant relationships
    """


@analytics.command("overview")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def overview(output_json: bool) -> None:
    """Show general database overview and statistics."""

    with session_scope() as session:
        repo = repository.ProblemRepository(session)

        # Get basic counts
        total_problems = repo.count_problems()

        # Count by subject
        subject_counts = {}
        for subject in schemas.Subject:
            count = repo.count_problems(subject=subject)
            if count > 0:
                subject_counts[subject.value] = count

        # Count derived problems
        derived_query = session.query(models.DerivedProblem).all()
        derived_count = len(derived_query)

        # Count by derived type
        derived_types = defaultdict(int)
        for derived in derived_query:
            derived_types[derived.derived_type] += 1

        # Count variants
        variant_query = session.query(models.ProblemVariant).all()
        variant_count = len(variant_query)

        # Count by difficulty
        difficulty_counts = {}
        for diff in [1, 2, 3]:
            count = repo.count_problems(
                difficulty_min=diff, difficulty_max=diff)
            if count > 0:
                difficulty_counts[diff] = count

        stats = {
            "total_problems": total_problems,
            "subjects": subject_counts,
            "derived_problems": derived_count,
            "derived_types": dict(derived_types),
            "variants": variant_count,
            "difficulty_distribution": difficulty_counts
        }

        if output_json:
            import json
            click.echo(json.dumps(stats, indent=2))
            return

        # Rich display
        console.print("📊 [bold cyan]Maya Database Overview[/bold cyan]")
        console.print()

        # Main stats table
        main_table = Table(title="General Statistics", style="blue")
        main_table.add_column("Metric", style="bold")
        main_table.add_column("Count", justify="right")

        main_table.add_row("Total Problems", str(total_problems))
        main_table.add_row("Derived Problems", str(derived_count))
        main_table.add_row("Problem Variants", str(variant_count))

        # Subject breakdown
        subject_table = Table(title="By Subject", style="green")
        subject_table.add_column("Subject", style="bold")
        subject_table.add_column("Count", justify="right")

        for subject, count in subject_counts.items():
            subject_table.add_row(subject.title(), str(count))

        # Difficulty breakdown
        diff_table = Table(title="By Difficulty", style="yellow")
        diff_table.add_column("Level", style="bold")
        diff_table.add_column("Count", justify="right")

        diff_names = {1: "Easy", 2: "Medium", 3: "Hard"}
        for diff, count in difficulty_counts.items():
            diff_table.add_row(diff_names[diff], str(count))

        # Display in columns
        console.print(Columns([main_table, subject_table, diff_table]))

        # Derived types if any
        if derived_types:
            console.print()
            derived_table = Table(
                title="Derived Problem Types", style="magenta")
            derived_table.add_column("Type", style="bold")
            derived_table.add_column("Count", justify="right")

            for dtype, count in derived_types.items():
                derived_table.add_row(dtype.replace(
                    "_", " ").title(), str(count))

            console.print(derived_table)


@analytics.command("subjects")
@click.option("--detailed", is_flag=True, default=False, show_default=True, help="Show detailed breakdown")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def subjects(detailed: bool, output_json: bool) -> None:
    """Show statistics by subject."""

    with session_scope() as session:
        repo = repository.ProblemRepository(session)

        subject_stats = {}

        for subject in schemas.Subject:
            problems = repo.list_problems(subject=subject, raw=True)
            if not problems:
                continue

            # Basic counts
            total = len(problems)

            # Difficulty distribution
            difficulties = [p.difficulty for p in problems if p.difficulty]
            diff_dist = {1: 0, 2: 0, 3: 0}
            for d in difficulties:
                if d in diff_dist:
                    diff_dist[d] += 1

            # Chapter distribution
            chapters = defaultdict(int)
            for p in problems:
                if p.chapter:
                    chapters[p.chapter] += 1

            # Derived problems count
            derived_count = session.query(models.DerivedProblem).join(
                models.Problem
            ).filter(models.Problem.subject == subject.value).count()

            subject_stats[subject.value] = {
                "total": total,
                "difficulty_distribution": diff_dist,
                "chapters": dict(chapters) if detailed else len(chapters),
                "derived_problems": derived_count
            }

        if output_json:
            import json
            click.echo(json.dumps(subject_stats, indent=2))
            return

        # Rich display
        console.print("📚 [bold cyan]Subject Analysis[/bold cyan]")
        console.print()

        for subject_name, stats in subject_stats.items():
            # Subject panel
            subject_table = Table(show_header=False, box=None)
            subject_table.add_column("Metric", style="bold")
            subject_table.add_column("Value")

            subject_table.add_row("Total Problems", str(stats["total"]))
            subject_table.add_row("Derived Problems",
                                  str(stats["derived_problems"]))

            if detailed:
                subject_table.add_row("Chapters", str(len(stats["chapters"])))
            else:
                subject_table.add_row("Chapters", str(stats["chapters"]))

            # Difficulty breakdown
            diff_dist = stats["difficulty_distribution"]
            diff_text = f"Easy: {diff_dist[1]}, Medium: {diff_dist[2]}, Hard: {diff_dist[3]}"
            subject_table.add_row("Difficulty", diff_text)

            console.print(
                Panel(subject_table, title=f"📖 {subject_name.title()}", style="blue"))

            # Show chapters if detailed
            if detailed and isinstance(stats["chapters"], dict) and stats["chapters"]:
                chapter_table = Table(title="Chapters", style="green")
                chapter_table.add_column("Chapter", style="bold")
                chapter_table.add_column("Problems", justify="right")

                for chapter, count in sorted(stats["chapters"].items()):
                    chapter_table.add_row(chapter, str(count))

                console.print(chapter_table)

            console.print()


@analytics.command("topics")
@click.option("--subject", type=click.Choice([s.value for s in schemas.Subject]), help="Filter by subject")
@click.option("--min-count", type=int, default=1, show_default=True, help="Minimum problem count to show")
@click.option("--limit", type=int, default=20, show_default=True, help="Maximum topics to show")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def topics(subject: Optional[str], min_count: int, limit: int, output_json: bool) -> None:
    """Show statistics by topic."""

    with session_scope() as session:
        repo = repository.ProblemRepository(session)

        # Get problems with optional subject filter
        subject_enum = schemas.Subject(subject) if subject else None
        problems = repo.list_problems(subject=subject_enum, raw=True)

        # Count topics
        topic_counts = defaultdict(int)
        topic_subjects = defaultdict(set)
        topic_difficulties = defaultdict(list)

        for problem in problems:
            if problem.topics:
                for topic in problem.topics:
                    if isinstance(topic, str) and topic.strip():
                        clean_topic = topic.strip()
                        topic_counts[clean_topic] += 1
                        topic_subjects[clean_topic].add(problem.subject)
                        if problem.difficulty:
                            topic_difficulties[clean_topic].append(
                                problem.difficulty)

        # Filter and sort
        filtered_topics = {
            topic: count for topic, count in topic_counts.items()
            if count >= min_count
        }
        sorted_topics = sorted(filtered_topics.items(),
                               key=lambda x: x[1], reverse=True)[:limit]

        if output_json:
            import json
            topic_data = {}
            for topic, count in sorted_topics:
                avg_diff = sum(topic_difficulties[topic]) / len(
                    topic_difficulties[topic]) if topic_difficulties[topic] else None
                topic_data[topic] = {
                    "count": count,
                    "subjects": list(topic_subjects[topic]),
                    "average_difficulty": round(avg_diff, 2) if avg_diff else None
                }
            click.echo(json.dumps(topic_data, indent=2))
            return

        # Rich display
        title = f"🏷️ Topic Analysis"
        if subject:
            title += f" - {subject.title()}"
        console.print(f"[bold cyan]{title}[/bold cyan]")
        console.print()

        if not sorted_topics:
            console.print("No topics found matching criteria.")
            return

        topic_table = Table(
            title=f"Top {len(sorted_topics)} Topics", style="green")
        topic_table.add_column("Topic", style="bold")
        topic_table.add_column("Problems", justify="right")
        topic_table.add_column("Subjects")
        topic_table.add_column("Avg Difficulty", justify="center")

        for topic, count in sorted_topics:
            subjects_str = ", ".join(sorted(topic_subjects[topic]))

            # Calculate average difficulty
            difficulties = topic_difficulties[topic]
            avg_diff = sum(difficulties) / \
                len(difficulties) if difficulties else 0
            diff_str = f"{avg_diff:.1f}" if avg_diff > 0 else "N/A"

            topic_table.add_row(topic, str(count), subjects_str, diff_str)

        console.print(topic_table)


@analytics.command("difficulty")
@click.option("--subject", type=click.Choice([s.value for s in schemas.Subject]), help="Filter by subject")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def difficulty(subject: Optional[str], output_json: bool) -> None:
    """Show difficulty distribution analysis."""

    with session_scope() as session:
        repo = repository.ProblemRepository(session)

        subject_enum = schemas.Subject(subject) if subject else None

        # Get difficulty distribution
        difficulty_stats = {}
        total_with_difficulty = 0

        for diff in [1, 2, 3]:
            count = repo.count_problems(
                subject=subject_enum, difficulty_min=diff, difficulty_max=diff)
            difficulty_stats[diff] = count
            total_with_difficulty += count

        # Count problems without difficulty
        total_problems = repo.count_problems(subject=subject_enum)
        without_difficulty = total_problems - total_with_difficulty

        # Get average difficulty by subject if no subject filter
        subject_averages = {}
        if not subject:
            for subj in schemas.Subject:
                problems = repo.list_problems(subject=subj, raw=True)
                difficulties = [p.difficulty for p in problems if p.difficulty]
                if difficulties:
                    avg = sum(difficulties) / len(difficulties)
                    subject_averages[subj.value] = round(avg, 2)

        stats = {
            "difficulty_distribution": difficulty_stats,
            "total_with_difficulty": total_with_difficulty,
            "without_difficulty": without_difficulty,
            "subject_averages": subject_averages
        }

        if output_json:
            import json
            click.echo(json.dumps(stats, indent=2))
            return

        # Rich display
        title = "📊 Difficulty Analysis"
        if subject:
            title += f" - {subject.title()}"
        console.print(f"[bold cyan]{title}[/bold cyan]")
        console.print()

        # Main difficulty table
        diff_table = Table(title="Difficulty Distribution", style="yellow")
        diff_table.add_column("Level", style="bold")
        diff_table.add_column("Count", justify="right")
        diff_table.add_column("Percentage", justify="right")

        diff_names = {1: "Easy", 2: "Medium", 3: "Hard"}
        for diff, count in difficulty_stats.items():
            percentage = (count / total_with_difficulty *
                          100) if total_with_difficulty > 0 else 0
            diff_table.add_row(
                diff_names[diff],
                str(count),
                f"{percentage:.1f}%"
            )

        if without_difficulty > 0:
            diff_table.add_row(
                "Unspecified",
                str(without_difficulty),
                f"{(without_difficulty / total_problems * 100):.1f}%"
            )

        console.print(diff_table)

        # Subject averages if available
        if subject_averages:
            console.print()
            avg_table = Table(
                title="Average Difficulty by Subject", style="blue")
            avg_table.add_column("Subject", style="bold")
            avg_table.add_column("Average", justify="right")

            for subj, avg in sorted(subject_averages.items()):
                avg_table.add_row(subj.title(), str(avg))

            console.print(avg_table)


@analytics.command("variants")
@click.option("--subject", type=click.Choice([s.value for s in schemas.Subject]), help="Filter by subject")
@click.option("--show-orphans", is_flag=True, default=False, show_default=True, help="Show problems without variants")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def variants(subject: Optional[str], show_orphans: bool, output_json: bool) -> None:
    """Show variant relationship analysis."""

    with session_scope() as session:
        repo = repository.ProblemRepository(session)

        # Get all variants
        variant_query = session.query(models.ProblemVariant)
        if subject:
            variant_query = variant_query.join(
                models.Problem, models.ProblemVariant.parent_problem_id == models.Problem.id
            ).filter(models.Problem.subject == subject)

        variants = variant_query.all()

        # Analyze variant relationships
        parent_counts = defaultdict(int)
        child_counts = defaultdict(int)
        relation_types = defaultdict(int)

        for variant in variants:
            parent_counts[variant.parent_problem_id] += 1
            child_counts[variant.child_problem_id] += 1
            relation_types[variant.relation_type] += 1

        # Find problems without variants
        orphan_count = 0
        if show_orphans:
            subject_enum = schemas.Subject(subject) if subject else None
            all_problems = repo.list_problems(subject=subject_enum, raw=True)
            all_problem_ids = {p.id for p in all_problems}
            variant_problem_ids = set(
                parent_counts.keys()) | set(child_counts.keys())
            orphan_count = len(all_problem_ids - variant_problem_ids)

        stats = {
            "total_variants": len(variants),
            "problems_with_variants": len(parent_counts),
            "variant_problems": len(child_counts),
            "relation_types": dict(relation_types),
            "orphan_problems": orphan_count if show_orphans else None
        }

        if output_json:
            import json
            click.echo(json.dumps(stats, indent=2))
            return

        # Rich display
        title = "🔗 Variant Analysis"
        if subject:
            title += f" - {subject.title()}"
        console.print(f"[bold cyan]{title}[/bold cyan]")
        console.print()

        # Main stats
        main_table = Table(title="Variant Statistics", style="blue")
        main_table.add_column("Metric", style="bold")
        main_table.add_column("Count", justify="right")

        main_table.add_row("Total Variant Relationships", str(len(variants)))
        main_table.add_row("Problems with Variants", str(len(parent_counts)))
        main_table.add_row("Variant Problems Created", str(len(child_counts)))

        if show_orphans:
            main_table.add_row("Problems without Variants", str(orphan_count))

        console.print(main_table)

        # Relation types
        if relation_types:
            console.print()
            rel_table = Table(
                title="Variant Relationship Types", style="green")
            rel_table.add_column("Relationship Type", style="bold")
            rel_table.add_column("Count", justify="right")

            for rel_type, count in sorted(relation_types.items()):
                display_name = rel_type.replace("_", " ").title()
                rel_table.add_row(display_name, str(count))

            console.print(rel_table)

        # Top variant producers
        if parent_counts:
            console.print()
            top_parents = sorted(parent_counts.items(),
                                 key=lambda x: x[1], reverse=True)[:10]

            parent_table = Table(
                title="Top Variant Producers", style="magenta")
            parent_table.add_column("Problem ID", style="bold")
            parent_table.add_column("Variants Created", justify="right")

            for problem_id, count in top_parents:
                parent_table.add_row(problem_id, str(count))

            console.print(parent_table)


def register_analytics_commands(cli_group: click.Group) -> None:
    """Register analytics commands with the main CLI group."""
    cli_group.add_command(analytics)
