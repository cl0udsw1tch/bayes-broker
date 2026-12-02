"""Run the AWS CLI against this project's account only.

Usage: ``bayes-broker-aws <aws cli arguments>``, e.g. ``bayes-broker-aws s3 ls``.

Credentials come from backend/.env (``AWS__*``). The CLI is pointed away from
~/.aws and any exported ``AWS_*`` variables, and every invocation first checks
the caller's account, refusing to run unless it matches ``AWS__ACCOUNT_ID``.
"""

import os
import subprocess
import sys

from bayes_broker.settings import Settings

from .settings import AwsSettings


def isolated_environment(aws: AwsSettings) -> dict[str, str]:
    environment = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
    environment.update(
        {
            "AWS_ACCESS_KEY_ID": aws.access_key_id,
            "AWS_SECRET_ACCESS_KEY": aws.secret_access_key.get_secret_value(),
            "AWS_REGION": aws.region,
            # Without these the CLI also reads ~/.aws, which may hold another account.
            "AWS_CONFIG_FILE": os.devnull,
            "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
        }
    )
    return environment


def caller_account(environment: dict[str, str]) -> str:
    identity = subprocess.run(
        ["aws", "sts", "get-caller-identity", "--query", "Account", "--output", "text"],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if identity.returncode != 0:
        raise SystemExit(f"AWS identity check failed: {identity.stderr.strip()}")
    return identity.stdout.strip()


def main() -> None:
    aws = Settings().aws
    if aws is None:
        raise SystemExit(
            "Set AWS__ACCOUNT_ID, AWS__ACCESS_KEY_ID and AWS__SECRET_ACCESS_KEY in backend/.env"
        )
    environment = isolated_environment(aws)
    account = caller_account(environment)
    if account != aws.account_id:
        raise SystemExit(
            f"Refusing to run: these credentials belong to account {account}, "
            f"not the project's account {aws.account_id}"
        )
    completed = subprocess.run(["aws", *sys.argv[1:]], env=environment, check=False)
    raise SystemExit(completed.returncode)
