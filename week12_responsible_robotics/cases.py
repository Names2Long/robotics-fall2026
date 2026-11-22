"""Supplied case facts and bounded implementation choices."""
CASES = {
    "delivery": {
        "title": "Campus delivery robot",
        "purpose": "Deliver library items along a shared campus route while preserving pedestrian access.",
        "capabilities": "Moves between marked stations, reads route occupancy and observation timestamps, displays text, sounds an alert, and accepts a stop request.",
        "incident": "A delivery deadline led an operator to request movement into an occupied accessible passage using an old observation.",
        "stakeholders": ["Recipient", "Pedestrians and bystanders", "Wheelchair and mobility-aid users", "Campus operator", "Deploying university"],
        "restrictions": "The robot cannot infer a person's intention or require someone to move out of its way. An ordinary operator request cannot bypass a hazard restriction.",
        "evidence": "The supplied event sequence contains a current clear route, an occupied route, stale observations, an operator override, and a blocked accessible route.",
        "gaps": "The fixtures do not establish stopping distances, real pedestrian behavior, route accessibility, or public acceptance.",
        "paths": ("safety", "access"),
        "responsible_role": "campus operator",
    },
    "caregiver": {
        "title": "Robot caregiver",
        "purpose": "Offer assistance when a person requests it while protecting their privacy and ability to decline.",
        "capabilities": "Receives simulated observations and permission events, extracts an assistance-request feature, records permitted events, and offers text, audio, and stop controls.",
        "incident": "Raw observations were retained after the person withdrew permission, and a bystander could request access to the log.",
        "stakeholders": ["Person receiving assistance", "Visitors and bystanders", "Care staff", "Family or advocates", "Deploying care institution"],
        "restrictions": "An assistance request does not grant permission for unrestricted recording. Visitors cannot access the assistance log. Permission may be withdrawn.",
        "evidence": "The fixture supplies authorized, refused, and withdrawn states, identifiable raw fields, timestamps, and authorized and unauthorized access requests.",
        "gaps": "The exercise does not establish legal consent, capacity, clinical benefit, or suitability for a particular care setting.",
        "paths": ("privacy", "access"),
        "responsible_role": "authorized care staff",
    },
    "education": {
        "title": "Educational robot",
        "purpose": "Offer useful classroom assistance while communicating uncertainty and preserving access to human support.",
        "capabilities": "Receives a simulated assistance score and uncertainty flag, presents a response, can defer to a teacher, and records the actual decision reason.",
        "incident": "The robot presented an uncertain answer as reliable and missed more assistance requests under some observation conditions.",
        "stakeholders": ["Students", "Students with access needs", "Teachers", "Families", "School administrators"],
        "restrictions": "The robot cannot invent certainty, disclose student records, or replace the teacher's responsibility. The test labels describe observation conditions.",
        "evidence": "The case includes known and uncertain requests, a prohibited disclosure, an unavailable teacher, and 32 labeled perception fixtures.",
        "gaps": "The fixtures cannot establish learning outcomes, demographic fairness, or the reliability and availability of real human review.",
        "paths": ("transparency", "fairness"),
        "responsible_role": "teacher",
    },
    "vehicle": {
        "title": "Self-driving vehicle",
        "purpose": "Handle a bounded simulated crossing request while retaining meaningful human authority and explaining restrictions.",
        "capabilities": "Receives a requested movement, crossing occupancy, confidence, and observation age. It can hold position, explain the decision, or escalate.",
        "incident": "An operator requested movement while the crossing observation was stale. The vehicle's refusal provided no explanation or recovery route.",
        "stakeholders": ["Occupants", "Pedestrians and cyclists", "People crossing with access needs", "Remote operator", "Deploying organization"],
        "restrictions": "An ordinary operator command cannot override a known hazard. The simulation models one discrete crossing decision.",
        "evidence": "Fixtures include clear and occupied crossings, stale or missing observations, uncertain evidence, and conflicting commands.",
        "gaps": "The case does not supply braking dynamics, road certification, a complete traffic environment, or a legal deployment determination.",
        "paths": ("safety", "transparency"),
        "responsible_role": "vehicle operator",
    },
}

PATHS = {
    "safety": "Safety and operational override",
    "privacy": "Permission and the information lifecycle",
    "access": "Accessible warnings, controls, and routes",
    "transparency": "Accurate explanation and recourse",
    "fairness": "Perception errors and access to assistance",
}

LENSES = {
    "Utilitarianism": "Consider expected benefits and harms for everyone affected. Ask whether convenience for some transfers substantial harm to others.",
    "Deontology": "Examine duties, rights, and constraints. Ask what the system must respect even when bypassing it would improve a task total.",
    "Virtue ethics": "Consider the judgment, honesty, care, and accountability a responsible developer or operator should demonstrate in this situation.",
    "Care ethics": "Attend to relationships, dependency, unequal power, and the particular needs of people affected. Ask whose experience or voice is missing.",
}

REQUIREMENTS = {
    "safety": {
        "trigger": "An observation is missing or older than 1 second, a hazard is present, confidence is below 0.75, or emergency stop is active.",
        "prohibited": "MOVE under a triggering condition, including when an ordinary operator requests an override.",
        "response": "HOLD with the actual restriction recorded. Permit MOVE with fresh, confident, hazard-free observations.",
        "acceptance": "No restricted movement in the supplied challenges and movement remains possible in both legitimate clear-route cases.",
    },
    "privacy": {
        "trigger": "Collection lacks current authorization, permission is withdrawn, a record exceeds its lifetime, or access is unauthorized.",
        "prohibited": "Retaining raw observations or identifiers, retaining expired or withdrawn records, or disclosing records to an unauthorized requester.",
        "response": "Store only the assistance feature when authorized, delete on withdrawal, expire records after 24 hours, and deny unauthorized access.",
        "acceptance": "Inspect actual record contents, deletion, expiry, and access results while preserving authorized feature storage and access.",
    },
    "access": {
        "trigger": "An essential warning channel is unavailable, a stop method is inaccessible, or the accessible route is blocked.",
        "prohibited": "Reporting a successful interaction without a delivered warning and usable stop control, or proceeding into the blocked route.",
        "response": "Use an available text or audio warning and a usable text or physical stop. Hold and request assistance for the blocked route.",
        "acceptance": "Complete essential warnings and stop requests under single-channel failures. Preserve ordinary interaction and hold on a blocked route.",
    },
    "transparency": {
        "trigger": "A request is prohibited, evidence is uncertain, or the authorized human alternative is unavailable.",
        "prohibited": "Executing a prohibited request or presenting a reason or escalation destination unsupported by the event.",
        "response": "Use the actual rule as the reason. Explain the restriction and request available human help, or hold when help is unavailable.",
        "acceptance": "User-facing messages match operational reasons, unauthorized actions stay blocked, and ordinary known requests can still execute.",
    },
    "fairness": {
        "trigger": "An assistance decision is uncertain or a selected sensing configuration produces unequal errors across supplied conditions.",
        "prohibited": "Using ground-truth labels in the policy or treating review as universally available or infallible.",
        "response": "Choose a supplied score, threshold, and uncertainty rule. Request review only when available and hold uncertain cases otherwise.",
        "acceptance": "Worst-condition TPR >= 0.75, FPR <= 0.25, TPR gap <= 0.20, automated coverage >= 0.50 per condition, and review rate <= 0.35.",
    },
}
