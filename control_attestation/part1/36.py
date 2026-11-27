def group_by_parity(numbers):
    result = {
        'even': [],
        'odd': []
    }

    for number in numbers:
        if number % 2 == 0:
            result['even'].append(number)
        else:
            result['odd'].append(number)

    return result