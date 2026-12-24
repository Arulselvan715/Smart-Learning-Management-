
def get_missing_skills(current_skills, required_skills):

    current = [skill.strip().lower() for skill in current_skills]
    required = [skill.strip().lower() for skill in required_skills]

    missing_skills = []

    for skill in required:
        if skill not in current:
            missing_skills.append(skill)

    return missing_skills


def calculate_skill_gap(current_skills, required_skills):

    missing_skills = get_missing_skills(
        current_skills,
        required_skills
    )

    total_skills = len(required_skills)
    matched_skills = total_skills - len(missing_skills)

    if total_skills == 0:
        percentage = 0
    else:
        percentage = (matched_skills / total_skills) * 100

    return {
        "current_skills": current_skills,
        "required_skills": required_skills,
        "missing_skills": missing_skills,
        "matched_skills": matched_skills,
        "total_skills": total_skills,
        "completion_percentage": round(percentage, 2)
    }
