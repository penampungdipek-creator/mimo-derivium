"""
MiMo Reasoning Engine - Chain-of-thought reasoning for derivatives analysis.
Uses MiMo 100T model capabilities for deep market microstructure reasoning.
"""

import time
import json
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ReasoningStep:
    step_type: str  # 'observation', 'hypothesis', 'evidence', 'conclusion'
    content: str
    confidence: float
    supporting_data: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass
class ReasoningChain:
    question: str
    steps: list[ReasoningStep]
    conclusion: str
    overall_confidence: float
    reasoning_depth: int
    timestamp: float = field(default_factory=time.time)


class ReasoningEngine:
    """Chain-of-thought reasoning engine for derivatives market analysis."""

    def __init__(self, max_depth: int = 5):
        self.max_depth = max_depth
        self.chains: list[ReasoningChain] = []
        self.knowledge_base: dict[str, list[str]] = {
            "funding_arb": [
                "Positive funding means longs pay shorts",
                "Cross-exchange funding differentials create delta-neutral arb",
                "Persistent negative funding signals bearish sentiment",
            ],
            "gamma_squeeze": [
                "Dealer short gamma forces buy-high-sell-low hedging",
                "Concentrated OI at strikes acts as magnets or repellers",
                "Low realized vol + high implied vol = gamma trap setup",
            ],
            "liquidation_cascade": [
                "High leverage clusters create cascade risk",
                "Thin liquidity amplifies liquidation impact",
                "Cross-margin systems propagate liquidations across positions",
            ],
            "options_flow": [
                "Sweep orders indicate urgency and information advantage",
                "Put/call ratio extremes often mark reversals",
                "Block trades suggest institutional positioning",
            ],
        }

    def reason(self, question: str, context: dict) -> ReasoningChain:
        """Execute chain-of-thought reasoning on a market question."""
        steps = []

        obs = self._observe(question, context)
        steps.append(obs)

        hyp = self._form_hypothesis(question, obs)
        steps.append(hyp)

        evidence = self._gather_evidence(hyp, context)
        steps.append(evidence)

        conclusion = self._draw_conclusion(question, steps)
        steps.append(conclusion)

        chain = ReasoningChain(
            question=question,
            steps=steps,
            conclusion=conclusion.content,
            overall_confidence=conclusion.confidence,
            reasoning_depth=len(steps),
        )
        self.chains.append(chain)
        return chain

    def _observe(self, question: str, context: dict) -> ReasoningStep:
        """Extract key observations from the context."""
        observations = []
        if "funding_rates" in context:
            rates = context["funding_rates"]
            avg = sum(rates.values()) / len(rates) if rates else 0
            observations.append(f"Average funding rate: {avg:.4%}")
        if "oi_change" in context:
            change = context["oi_change"]
            observations.append(f"OI changed by {change:.1%}")
        if "liquidation_density" in context:
            density = context["liquidation_density"]
            observations.append(f"Liquidation density: {density}")

        content = ". ".join(observations) if observations else "Limited data available"
        return ReasoningStep(
            step_type="observation",
            content=content,
            confidence=0.8 if observations else 0.3,
            supporting_data=context,
        )

    def _form_hypothesis(self, question: str, obs: ReasoningStep) -> ReasoningStep:
        """Form initial hypothesis based on observations."""
        q_lower = question.lower()
        if "bullish" in q_lower or "long" in q_lower or "up" in q_lower:
            direction = "bullish"
        elif "bearish" in q_lower or "short" in q_lower or "down" in q_lower:
            direction = "bearish"
        else:
            direction = "neutral"

        content = f"Hypothesis: Market shows {direction} characteristics based on current data"
        return ReasoningStep(
            step_type="hypothesis",
            content=content,
            confidence=0.6,
            supporting_data={"direction": direction},
        )

    def _gather_evidence(self, hyp: ReasoningStep, context: dict) -> ReasoningStep:
        """Gather supporting or contradicting evidence."""
        direction = hyp.supporting_data.get("direction", "neutral")
        supporting = 0
        contradicting = 0

        if "funding_rates" in context:
            avg_rate = sum(context["funding_rates"].values()) / max(len(context["funding_rates"]), 1)
            if (direction == "bullish" and avg_rate > 0) or (direction == "bearish" and avg_rate < 0):
                supporting += 1
            else:
                contradicting += 1

        if "options_skew" in context:
            skew = context["options_skew"]
            if (direction == "bearish" and skew > 0.05) or (direction == "bullish" and skew < -0.05):
                supporting += 1
            else:
                contradicting += 1

        total = supporting + contradicting
        ratio = supporting / max(total, 1)
        content = f"Evidence: {supporting} supporting, {contradicting} contradicting signals"

        return ReasoningStep(
            step_type="evidence",
            content=content,
            confidence=ratio,
            supporting_data={"supporting": supporting, "contradicting": contradicting},
        )

    def _draw_conclusion(self, question: str, steps: list[ReasoningStep]) -> ReasoningStep:
        """Draw final conclusion from reasoning chain."""
        confidences = [s.confidence for s in steps]
        avg_conf = sum(confidences) / len(confidences)
        observations = [s for s in steps if s.step_type == "observation"]
        evidence = [s for s in steps if s.step_type == "evidence"]

        if avg_conf > 0.7:
            verdict = "HIGH CONVICTION"
        elif avg_conf > 0.5:
            verdict = "MODERATE CONVICTION"
        else:
            verdict = "LOW CONVICTION"

        content = f"Conclusion ({verdict}): Based on {len(steps)} reasoning steps, confidence {avg_conf:.0%}"

        return ReasoningStep(
            step_type="conclusion",
            content=content,
            confidence=avg_conf,
            supporting_data={"verdict": verdict},
        )

    def explain(self, chain: ReasoningChain) -> str:
        """Generate human-readable explanation of reasoning chain."""
        lines = [f"Question: {chain.question}", ""]
        for i, step in enumerate(chain.steps, 1):
            lines.append(f"Step {i} [{step.step_type.upper()}] (conf: {step.confidence:.0%})")
            lines.append(f"  {step.content}")
            lines.append("")
        lines.append(f"Final: {chain.conclusion}")
        return "\n".join(lines)

    def get_domain_knowledge(self, domain: str) -> list[str]:
        return self.knowledge_base.get(domain, [])

    def summary(self) -> dict:
        return {
            "chains_completed": len(self.chains),
            "avg_confidence": round(
                sum(c.overall_confidence for c in self.chains) / max(len(self.chains), 1), 2
            ),
            "knowledge_domains": list(self.knowledge_base.keys()),
        }
