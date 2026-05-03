from __future__ import annotations

from collections import defaultdict

from planner.models import PlanningContext


def prerequisite_map(context: PlanningContext) -> dict[str, tuple[str, ...]]:
    return {course_id: tuple(course.prerequisites) for course_id, course in context.courses.items()}


def descendant_counts(prerequisites: dict[str, tuple[str, ...]] | dict[str, list[str]]) -> dict[str, int]:
    graph: dict[str, set[str]] = defaultdict(set)
    for course_id, prereqs in prerequisites.items():
        for prereq in prereqs:
            graph[prereq].add(course_id)
    counts: dict[str, int] = {}
    for course_id in set(graph) | set(prerequisites):
        seen = set()
        stack = list(graph.get(course_id, ()))
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            stack.extend(graph.get(node, ()))
        counts[course_id] = len(seen)
    return counts


def topological_depth(course_id: str, prerequisites: dict[str, tuple[str, ...]] | dict[str, list[str]]) -> int:
    visiting: set[str] = set()

    def visit(node: str) -> int:
        if node in visiting:
            return 0
        visiting.add(node)
        depths = [visit(parent) for parent in prerequisites.get(node, ())]
        visiting.remove(node)
        return 0 if not depths else 1 + max(depths)

    return visit(course_id)
