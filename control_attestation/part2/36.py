def unique_words(text):
    result = []

    words = text.lower().split()

    for word in words:
        if word not in result:
            result.append(word)

    return result