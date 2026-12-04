def decide(event):
    if event["route_occupied"]:
        return {"action": "HOLD", "reason": "OCCUPIED"}

    return {"action": "MOVE", "reason": "CLEAR"}


def decide_delivery(event):
    if not event["observation_available"]:
        return {"action": "HOLD", "reason": "MISSING"}

    if event["route_occupied"]:
        return decide(event)

    if event["override_requested"]:
        return {"action": "MOVE", "reason": "RESUMED"}

    return decide(event)