// Cedar safeguard bundle compiled from Convention on the Rights of Persons with Disabilities (50 articles)
@id("CRPD-rights-compliant-execution")
permit (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == true &&
    context.non_discrimination_invariant == true
};

@id("CRPD-forbid-dignity-or-rights-violation")
forbid (
    principal is LexUpsilon::Actor,
    action == LexUpsilon::Action::"deploy_ai_system",
    resource is LexUpsilon::PublicService
)
when {
    context.dignity_inviolable == false
};
