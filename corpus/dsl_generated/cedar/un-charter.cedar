// Cedar safeguard bundle compiled from Charter of the United Nations (111 articles)
@id("UN_CHARTER-rights-compliant-execution")
permit (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == true &&
    context.non_discrimination_invariant == true
};

@id("UN_CHARTER-forbid-dignity-or-rights-violation")
forbid (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == false
};
