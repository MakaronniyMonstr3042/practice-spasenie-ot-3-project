def top_authors(books, n):
    if n <= 0:
        return []

    counts = {}

    for title, author in books:
        if author in counts:
            counts[author] += 1
        else:
            counts[author] = 1

    authors = list(counts.items())

    for i in range(len(authors)):
        for j in range(len(authors) - 1 - i):

            author1, count1 = authors[j]
            author2, count2 = authors[j + 1]

            if count1 < count2 or (
                count1 == count2 and author1 > author2
            ):
                authors[j], authors[j + 1] = (
                    authors[j + 1],
                    authors[j]
                )

    return [author for author, count in authors[:n]]