"""Performance agent module."""

from __future__ import annotations

from collections import defaultdict

from db.models import PerformanceAnalysis


class PerformanceAgent:
    """Analyzes learning performance, weak areas, and trend direction."""

    async def analyze(self, performance_data: list[dict]) -> PerformanceAnalysis:
        """Calculate average accuracy, weak areas, and trend from performance history."""
        try:
            if not performance_data:
                return PerformanceAnalysis(
                    weak_areas=[],
                    suggestions=["Add performance entries to enable adaptive coaching."],
                    trend="stable",
                    average_accuracy=0.0,
                )

            by_topic: dict[str, list[float]] = defaultdict(list)
            accuracies: list[float] = []
            for item in performance_data:
                topic = str(item["topic"])
                acc = float(item["accuracy"])
                by_topic[topic].append(acc)
                accuracies.append(acc)

            weak_areas = [
                topic
                for topic, values in by_topic.items()
                if (sum(values) / len(values) < 0.6) or any(value < 0.6 for value in values)
            ]
            average_accuracy = sum(accuracies) / len(accuracies)

            first = accuracies[0]
            last = accuracies[-1]
            if last - first > 0.05:
                trend = "improving"
            elif first - last > 0.05:
                trend = "declining"
            else:
                trend = "stable"

            suggestions = []
            if weak_areas:
                suggestions.append(f"Prioritize remedial sessions for: {', '.join(weak_areas)}")
                suggestions.append("Use shorter drills with immediate feedback for weak topics.")
            if average_accuracy < 0.6:
                suggestions.append("Increase fundamentals review before attempting timed practice sets.")
            if trend == "declining":
                suggestions.append("Reduce session length and increase review frequency.")
            if trend == "improving":
                suggestions.append("Increase challenge difficulty gradually to sustain gains.")
            if not suggestions:
                suggestions.append("Maintain consistent practice cadence and weekly review.")

            return PerformanceAnalysis(
                weak_areas=weak_areas,
                suggestions=suggestions,
                trend=trend,
                average_accuracy=round(average_accuracy, 4),
            )
        except Exception as exc:
            raise RuntimeError(f"Performance agent failed: {exc}") from exc
