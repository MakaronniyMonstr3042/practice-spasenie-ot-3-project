def stats(students):
    if not students:
        return (None, None, None)

    grades = [grade for name, grade in students]

    min_grade = min(grades)
    max_grade = max(grades)
    avg_grade = round(sum(grades) / len(grades), 2)

    return (min_grade, max_grade, avg_grade)