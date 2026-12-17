// Neighbour sees tonight's alert only with farmer consent and when assigned.
permit (
    principal,
    action == Action::"ViewTonightsAlert",
    resource
)
when {
    principal.role == "neighbour" &&
    resource.consentEscalation &&
    resource has assignedNeighbour &&
    resource.assignedNeighbour == principal
};

// KVK volunteer sees and acknowledges escalations for their own village only.
permit (
    principal,
    action in [Action::"ViewTonightsAlert", Action::"AcknowledgeEscalation"],
    resource
)
when {
    principal.role == "kvk" &&
    resource.consentEscalation &&
    principal.villageId == resource.villageId
};

// Never expose farmer history or exact GPS coordinates to neighbours or volunteers.
forbid (
    principal,
    action in [Action::"ViewFarmerHistory", Action::"ViewExactLocation"],
    resource
)
when {
    principal.role in ["neighbour", "kvk"]
};
