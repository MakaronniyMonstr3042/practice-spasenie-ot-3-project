def top_three_by_grade(students):
    top = []

    for name, grade in students:
        position = len(top)

        for i in range(len(top)):
            if grade > top[i][1]:
                position = i
                break

        top.insert(position, (name, grade))

        if len(top) > 3:
            top.pop()

    return [name for name, grade in top]