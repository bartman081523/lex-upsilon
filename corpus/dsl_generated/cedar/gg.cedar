// Cedar safeguard bundle compiled from Basic Law for the Federal Republic of Germany (201 articles)
@id("GG-rights-compliant-execution")
permit (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == true &&
    context.non_discrimination_invariant == true
};

@id("GG-forbid-dignity-or-rights-violation")
forbid (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == false
};
