from labkit.checks import identity, run


@run
def check(ctx):
    me = identity()
    if me["Arn"].endswith(":root"):
        return f"Signed in, but as the root user of {me['Account']}. Use an IAM Identity Center user for the labs."
    return f"You're signed in to account {me['Account']} as {me['Arn'].split('/')[-1]}."
