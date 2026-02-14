def generate_recruiter_summary(master, risks):
    summary = f"""
Candidate Evaluation Summary

Overall Score: {master.overall_score}/10

Strength Areas:
- Speech clarity and communication flow assessed
- Professional tone measured

Risk Flags:
"""

    if risks:
        for risk in risks:
            summary += f"\n- {risk['risk']} ({risk['severity']}): {risk['reason']}"
    else:
        summary += "\n- No major risk flags detected."

    return summary.strip()


def generate_candidate_summary(priorities, recommendations):
    lines = [
        "Candidate Improvement Plan",
        "",
        "Top 3 Improvement Areas:",
    ]
    for idx, area in enumerate(priorities, 1):
        lines.append(f"{idx}. {area}")

    lines.append("")
    lines.append("Actionable Recommendations:")
    for idx, tip in enumerate(recommendations, 1):
        lines.append(f"{idx}. {tip}")

    return "\n".join(lines)
