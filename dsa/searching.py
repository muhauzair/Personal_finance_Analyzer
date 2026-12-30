def linear_search(values, target):
    for i in range(len(values)):
        if values[i] == target:
            return i
    return -1


def binary_search(values, target):
    # Input must already be sorted.
    low = 0
    high = len(values) - 1
    while low <= high:
        mid = (low + high) // 2
        if values[mid] == target:
            return mid
        if values[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
