"""Analytics and statistics commands for Maya database."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Any, Optional
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns

# Removed SQLite dependency - using Git-based storage
from maya.core import repository, schemas
from maya.core.analytics import AnalyticsEngine, AnalyticsTimeframe, AnalyticsMetric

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
@click.option("--timeframe", type=click.Choice([t.value for t in AnalyticsTimeframe]), 
              default=AnalyticsTimeframe.ALL_TIME.value, show_default=True,
              help="Time frame for analytics")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def overview(timeframe: str, output_json: bool) -> None:
    """Show general database overview and statistics."""

    timeframe_enum = AnalyticsTimeframe(timeframe)
    
    # Use enhanced analytics engine with caching
    with AnalyticsEngine() as engine:
        overview_data = engine.get_overview(timeframe_enum)
    
    if output_json:
        # Convert dataclass to dict for JSON output
        from dataclasses import asdict
        click.echo(json.dumps(asdict(overview_data), indent=2, default=str))
        return

    # Rich display
    console.print("📊 [bold cyan]Maya Database Overview[/bold cyan]")
    console.print()

    # Main stats table
    main_table = Table(title="General Statistics", style="blue")
    main_table.add_column("Metric", style="bold")
    main_table.add_column("Count", justify="right")

    main_table.add_row("Total Problems", str(overview_data.total_problems))
    main_table.add_row("Derived Problems", str(overview_data.total_derived))
    main_table.add_row("Problem Variants", str(overview_data.total_variants))
    main_table.add_row("Subjects", str(overview_data.subject_count))

    # Subject breakdown
    subject_table = Table(title="By Subject", style="green")
    subject_table.add_column("Subject", style="bold")
    subject_table.add_column("Count", justify="right")

    for subject_name, subject_stats in overview_data.subjects.items():
        subject_table.add_row(subject_name.title(), str(subject_stats.total_problems))

    # Difficulty breakdown
    diff_table = Table(title="By Difficulty", style="yellow")
    diff_table.add_column("Level", style="bold")
    diff_table.add_column("Count", justify="right")
    diff_table.add_column("Percentage", justify="right")

    diff_names = {1: "Easy", 2: "Medium", 3: "Hard"}
    difficulty = overview_data.difficulty
    
    for level, name in diff_names.items():
        count = getattr(difficulty, name.lower())
        percentage = difficulty.distribution_percent.get(name.lower(), 0)
        diff_table.add_row(name, str(count), f"{percentage:.1f}%")
    
    if difficulty.unassigned > 0:
        total = difficulty.total
        unassigned_pct = (difficulty.unassigned / total * 100) if total > 0 else 0
        diff_table.add_row("Unassigned", str(difficulty.unassigned), f"{unassigned_pct:.1f}%")

    # Display in columns
    console.print(Columns([main_table, subject_table, diff_table]))

    # Derived types if any
    if overview_data.derived_types.total > 0:
        console.print()
        derived_table = Table(title="Derived Problem Types", style="magenta")
        derived_table.add_column("Type", style="bold")
        derived_table.add_column("Count", justify="right")

        derived_types = overview_data.derived_types
        type_mapping = {
            "mcq_single": "MCQ Single",
            "mcq_multi": "MCQ Multi",
            "integer_type": "Integer Type",
            "assertion_reason": "Assertion Reason",
            "match_type": "Match Type",
            "subjective_type": "Subjective"
        }
        
        for attr_name, display_name in type_mapping.items():
            count = getattr(derived_types, attr_name, 0)
            if count > 0:
                derived_table.add_row(display_name, str(count))

        console.print(derived_table)
    
    # Activity and quality stats
    if timeframe_enum != AnalyticsTimeframe.ALL_TIME:
        console.print()
        activity_table = Table(title="Recent Activity", style="cyan")
        activity_table.add_column("Metric", style="bold")
        activity_table.add_column("Count", justify="right")
        
        activity = overview_data.activity
        activity_table.add_row("Problems (Last 7 days)", str(activity.problems_last_7_days))
        activity_table.add_row("Problems (Last 30 days)", str(activity.problems_last_30_days))
        activity_table.add_row("Creation Trend", activity.creation_trend.title())
        
        console.print(activity_table)
    
    # Quality metrics
    console.print()
    quality_table = Table(title="Quality Metrics", style="bright_green")
    quality_table.add_column("Metric", style="bold")
    quality_table.add_column("Value", justify="right")
    
    quality = overview_data.quality
    quality_table.add_row("Completeness Score", f"{quality.completeness_score:.1f}%")
    quality_table.add_row("Problems with Solutions", str(quality.problems_with_solutions))
    quality_table.add_row("Problems with Topics", str(quality.problems_with_topics))
    quality_table.add_row("Avg Topics per Problem", f"{quality.avg_topics_per_problem:.1f}")
    
    console.print(quality_table)


@analytics.command("subjects")
@click.option("--detailed", is_flag=True, default=False, show_default=True, help="Show detailed breakdown")
@click.option("--timeframe", type=click.Choice([t.value for t in AnalyticsTimeframe]), 
              default=AnalyticsTimeframe.ALL_TIME.value, show_default=True,
              help="Time frame for analytics")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def subjects(detailed: bool, timeframe: str, output_json: bool) -> None:
    """Show statistics by subject."""

    timeframe_enum = AnalyticsTimeframe(timeframe)
    
    # Use enhanced analytics engine
    with AnalyticsEngine() as engine:
        overview_data = engine.get_overview(timeframe_enum)
    
    if output_json:
        # Convert subject stats to dict for JSON output
        from dataclasses import asdict
        subject_data = {name: asdict(stats) for name, stats in overview_data.subjects.items()}
        click.echo(json.dumps(subject_data, indent=2, default=str))
        return

    # Rich display
    console.print("📚 [bold cyan]Subject Analysis[/bold cyan]")
    console.print()

    if not overview_data.subjects:
        console.print("No subjects found with problems.")
        return

    for subject_name, subject_stats in overview_data.subjects.items():
        # Subject panel
        subject_table = Table(show_header=False, box=None)
        subject_table.add_column("Metric", style="bold")
        subject_table.add_column("Value")

        subject_table.add_row("Total Problems", str(subject_stats.total_problems))
        subject_table.add_row("Variants", str(subject_stats.variants))
        subject_table.add_row("Chapters", str(subject_stats.chapter_count))
        subject_table.add_row("Topics", str(subject_stats.topic_count))

        # Difficulty breakdown
        diff = subject_stats.difficulty
        diff_text = f"Easy: {diff.easy}, Medium: {diff.medium}, Hard: {diff.hard}"
        if diff.unassigned > 0:
            diff_text += f", Unassigned: {diff.unassigned}"
        subject_table.add_row("Difficulty", diff_text)

        # Derived types summary
        derived = subject_stats.derived_types
        if derived.total > 0:
            subject_table.add_row("Derived Problems", str(derived.total))
            subject_table.add_row("Most Common Type", derived.most_common.replace("_", " ").title())

        # Recent activity if timeframe is not all time
        if timeframe_enum != AnalyticsTimeframe.ALL_TIME and subject_stats.recent_activity > 0:
            subject_table.add_row("Recent Activity", str(subject_stats.recent_activity))

        console.print(Panel(subject_table, title=f"📖 {subject_name.title()}", style="blue"))

        # Show detailed breakdown if requested
        if detailed:
            # Chapters breakdown
            if subject_stats.chapters:
                chapter_table = Table(title="Chapters", style="green")
                chapter_table.add_column("Chapter", style="bold")
                chapter_table.add_column("Problems", justify="right")

                for chapter, count in sorted(subject_stats.chapters.items(), key=lambda x: x[1], reverse=True):
                    chapter_table.add_row(chapter, str(count))

                console.print(chapter_table)

            # Top topics
            if subject_stats.topics:
                topic_table = Table(title="Top Topics", style="cyan")
                topic_table.add_column("Topic", style="bold")
                topic_table.add_column("Problems", justify="right")

                # Show top 10 topics
                sorted_topics = sorted(subject_stats.topics.items(), key=lambda x: x[1], reverse=True)[:10]
                for topic, count in sorted_topics:
                    topic_table.add_row(topic, str(count))

                console.print(topic_table)

            # Derived types breakdown
            if derived.total > 0:
                derived_table = Table(title="Derived Problem Types", style="magenta")
                derived_table.add_column("Type", style="bold")
                derived_table.add_column("Count", justify="right")

                type_mapping = {
                    "mcq_single": "MCQ Single",
                    "mcq_multi": "MCQ Multi", 
                    "integer_type": "Integer Type",
                    "assertion_reason": "Assertion Reason",
                    "match_type": "Match Type",
                    "subjective_type": "Subjective"
                }
                
                for attr_name, display_name in type_mapping.items():
                    count = getattr(derived, attr_name, 0)
                    if count > 0:
                        derived_table.add_row(display_name, str(count))

                console.print(derived_table)

        console.print()


@analytics.command("topics")
@click.option("--subject", type=click.Choice([s.value for s in schemas.Subject]), help="Filter by subject")
@click.option("--min-count", type=int, default=1, show_default=True, help="Minimum problem count to show")
@click.option("--limit", type=int, default=20, show_default=True, help="Maximum topics to show")
@click.option("--json", "output_json", is_flag=True, default=False, show_default=True, help="Output as JSON")
@click.help_option("-h", "--help")
def topics(subject: Optional[str], min_count: int, limit: int, output_json: bool) -> None:
    """Show statistics by topic."""

    repo = repository.ProblemRepository()

    # Get problems with optional subject filter
    subject_enum = schemas.Subject(subject) if subject else None
    problems = repo.list_problems(subject=subject_enum, raw=True)

    # Count topics
    topic_counts = defaultdict(int)
    topic_subjects = defaultdict(set)
    topic_difficulties = defaultdict(list)

    for problem in problems:
        if problem.get("topics"):
            for topic in problem["topics"]:
                if isinstance(topic, str) and topic.strip():
                    clean_topic = topic.strip()
                    topic_counts[clean_topic] += 1
                    topic_subjects[clean_topic].add(problem.get("subject", "unknown"))
                    if problem.get("difficulty"):
                        topic_difficulties[clean_topic].append(
                            problem["difficulty"])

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

    repo = repository.ProblemRepository()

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
            difficulties = [p.get("difficulty") for p in problems if p.get("difficulty")]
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

    repo = repository.ProblemRepository()
    stats = repo.get_repository_statistics()

    # Get all problems to analyze relationships
    subject_enum = schemas.Subject(subject) if subject else None
    problems = repo.list_problems(subject=subject_enum, raw=True)

    # Analyze variant relationships using Git-based data
    parent_counts = defaultdict(int)
    child_counts = defaultdict(int)
    relation_types = defaultdict(int)

    # Get variant relationships from Git repository
    for problem in problems:
        problem_id = problem.get("problem_id")
        if problem_id:
            relationships = repo.get_problem_relationships(problem_id)
            if relationships.get("variants"):
                parent_counts[problem_id] += len(relationships["variants"])
            if relationships.get("parent"):
                child_counts[problem_id] += 1
                # Infer relation type from problem type
                if problem.get("type") == "variant":
                    relation_types["variant"] += 1
                elif problem.get("type") == "derived":
                    relation_types["derived"] += 1

    # Find problems without variants
    orphan_count = 0
    if show_orphans:
        subject_enum = schemas.Subject(subject) if subject else None
        all_problems = repo.list_problems(subject=subject_enum, raw=True)
        all_problem_ids = {p.get("problem_id") for p in all_problems if p.get("problem_id")}
        variant_problem_ids = set(parent_counts.keys()) | set(child_counts.keys())
        orphan_count = len(all_problem_ids - variant_problem_ids)

    variant_stats = {
        "total_variants": sum(parent_counts.values()),
        "problems_with_variants": len(parent_counts),
        "variant_problems": len(child_counts),
        "relation_types": dict(relation_types),
        "orphan_problems": orphan_count if show_orphans else None
    }

    if output_json:
        import json
        click.echo(json.dumps(variant_stats, indent=2))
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

    main_table.add_row("Total Variant Relationships", str(variant_stats["total_variants"]))
    main_table.add_row("Problems with Variants", str(variant_stats["problems_with_variants"]))
    main_table.add_row("Variant Problems Created", str(variant_stats["variant_problems"]))

    if show_orphans:
        main_table.add_row("Problems without Variants", str(variant_stats["orphan_problems"] or 0))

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
