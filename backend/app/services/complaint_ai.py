
import json
import os

from groq import Groq

from app.services.complaint import get_student_complaints


def generate_complaint_insights(db, current_user):
    complaints = get_student_complaints(db, current_user)

    if not complaints:
        return {
            "summary": "You have not submitted any complaints yet.",
            "severity_score": 0,
            "severity_label": "No data",
            "reasoning": "There are no complaints to analyse.",
        }

    complaint_data = [
        {
            "title": c.title,
            "description": c.description,
            "category_id": c.category_id,
            "priority_id": c.priority_id,
            "status_id": c.status_id,
            "created_at": c.created_at.isoformat(),
        }
        for c in complaints
    ]

    client = Groq(api_key=os.environ["GROQ_API_KEY"])

    response = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        messages=[
            {
                "role": "system",
                "content": """
You analyse campus complaint records.

Summarise the student's overall complaint history.
Generate a hypothetical severity score from 0 to 10,
based on the frequency, nature, recurrence and urgency
of the reported issues.

This is an indicative analytical score, NOT an official
complaint priority or assessment of the student.

Return valid JSON only, with these fields:
{
  "summary": "Concise summary",
  "severity_score": 0,
  "severity_label": "Low/Moderate/High",
  "reasoning": "Brief explanation"
}
"""
            },
            {
                "role": "user",
                "content": json.dumps(complaint_data),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )

    return json.loads(response.choices[0].message.content)
