def group_by_first_letter(words):
    dict = {}

    for word in words:
        if not word:
            continue

        key = word[0]

        if key in dict:
            dict[key].append(word)
        else:
            dict[key] = [word]

    return dict