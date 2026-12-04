def decide(event):
    if event["route_occupied"]:
        return {"action": "HOLD", "reason": "OCCUPIED"}

    return {"action": "MOVE", "reason": "CLEAR"}