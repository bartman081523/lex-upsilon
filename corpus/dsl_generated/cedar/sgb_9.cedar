// Cedar safeguard bundle compiled from German Social Code Book IX - Rehabilitation and Participation of Persons with Disabilities (249 articles)
@id("SGB_IX-rights-compliant-execution")
permit (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == true &&
    context.non_discrimination_invariant == true
};

@id("SGB_IX-forbid-dignity-or-rights-violation")
forbid (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == false
};
