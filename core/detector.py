def detect_deadlock(allocation, request, available):
    work = available[:]
    finished = [all(value == 0 for value in row) for row in allocation]
    sequence = []

    changed = True
    while changed:
        changed = False
        for i in range(len(allocation)):
            if not finished[i] and all(request[i][j] <= work[j] for j in range(len(work))):
                work = [work[j] + allocation[i][j] for j in range(len(work))]
                finished[i] = True
                sequence.append(i)
                changed = True

    blocked = [i for i, done in enumerate(finished) if not done]
    return {
        "deadlock": bool(blocked),
        "blocked": blocked,
        "completion_sequence": sequence,
        "work_after": work
    }
