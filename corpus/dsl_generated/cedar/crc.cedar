// Cedar safeguard bundle compiled from Convention on the Rights of the Child (54 articles)
@id("CRC-rights-compliant-execution")
permit (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == true &&
    context.non_discrimination_invariant == true
};

@id("CRC-forbid-dignity-or-rights-violation")
forbid (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == false
};
