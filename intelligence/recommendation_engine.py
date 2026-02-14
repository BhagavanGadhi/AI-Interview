def generate_recommendations(priorities):
    recommendations = []

    for item in priorities:
        if item == "Content Quality":
            recommendations.append(
                "Practice structured STAR-based answers with measurable impact."
            )
        elif item == "Language Quality":
            recommendations.append(
                "Improve grammar accuracy and use professional technical vocabulary."
            )
        elif item == "Behavioral Confidence":
            recommendations.append(
                "Use ownership-driven and impact-focused statements."
            )
        elif item == "Speech Delivery":
            recommendations.append(
                "Improve pause control, reduce fillers, and keep answer cadence steady."
            )
        elif item == "Professional Tone":
            recommendations.append(
                "Use formal vocabulary and remove informal/slang expressions."
            )
        elif item == "Topic Relevance":
            recommendations.append(
                "Anchor every response to role-specific skills from the job description."
            )
        else:
            recommendations.append(
                f"Improve {item.lower()} with focused practice and mock interviews."
            )

    return recommendations
