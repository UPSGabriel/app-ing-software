def validate_ecuadorian_cedula(value: str) -> bool:
    if not value.isdigit() or len(value) != 10:
        return False
    province = int(value[:2])
    third = int(value[2])
    if province < 1 or province > 24 or third >= 6:
        return False
    total = 0
    for index, char in enumerate(value[:9]):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    verifier = (10 - total % 10) % 10
    return verifier == int(value[9])


def validate_ecuadorian_ruc(value: str) -> bool:
    if not value.isdigit() or len(value) != 13 or value[-3:] != "001":
        return False
    third = int(value[2])
    if third < 6:
        return validate_ecuadorian_cedula(value[:10])
    if third == 6:
        weights = (3, 2, 7, 6, 5, 4, 3, 2)
        total = sum(int(value[i]) * weights[i] for i in range(8))
        verifier = (11 - total % 11) % 11
        return verifier == int(value[8])
    if third == 9:
        weights = (4, 3, 2, 7, 6, 5, 4, 3, 2)
        total = sum(int(value[i]) * weights[i] for i in range(9))
        verifier = (11 - total % 11) % 11
        return verifier == int(value[9])
    return False
