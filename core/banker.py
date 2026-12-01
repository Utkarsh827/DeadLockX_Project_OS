def calculate_need(allocation, maximum):
    return [
        [maximum[i][j] - allocation[i][j] for j in range(len(allocation[i]))]
        for i in range(len(allocation))
    ]


def safety_check(allocation, maximum, available):
    need = calculate_need(allocation, maximum)
    work = available[:]
    finished = [False] * len(allocation)
    sequence = []
    steps = []

    while len(sequence) < len(allocation):
        selected = None
        for i in range(len(allocation)):
            if not finished[i] and all(need[i][j] <= work[j] for j in range(len(work))):
                selected = i
                break
        if selected is None:
            break
        before = work[:]
        work = [work[j] + allocation[selected][j] for j in range(len(work))]
        finished[selected] = True
        sequence.append(selected)
        steps.append({
            "process": selected,
            "need": need[selected][:],
            "work_before": before,
            "work_after": work[:]
        })

    return {
        "safe": all(finished),
        "sequence": sequence,
        "need": need,
        "unfinished": [i for i, done in enumerate(finished) if not done],
        "steps": steps
    }


def request_check(allocation, maximum, available, process_index, request):
    if any(request[j] > maximum[process_index][j] - allocation[process_index][j]
           for j in range(len(available))):
        return {"granted": False, "reason": "Request exceeds this process's remaining declared maximum."}

    if any(request[j] > available[j] for j in range(len(available))):
        return {"granted": False, "reason": "Not enough resources are currently available."}

    trial_allocation = [row[:] for row in allocation]
    trial_available = available[:]
    for j in range(len(available)):
        trial_allocation[process_index][j] += request[j]
        trial_available[j] -= request[j]

    result = safety_check(trial_allocation, maximum, trial_available)
    if result["safe"]:
        return {"granted": True, "reason": "Request is safe.", "safety": result}
    return {
        "granted": False,
        "reason": "Granting this request would leave the system in an unsafe state.",
        "safety": result
    }
