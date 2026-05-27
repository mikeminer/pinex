import argparse

from execution_layer.db import SessionLocal, init_db
from execution_layer.schemas import TenantCreate
from execution_layer.services import create_tenant
from execution_layer.settings import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a SaaS tenant and print one-time secrets.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email")
    parser.add_argument("--slug")
    parser.add_argument("--plan", choices=["starter", "pro", "desk"], default="starter")
    args = parser.parse_args()

    init_db()
    settings = get_settings()
    with SessionLocal() as db:
        tenant = create_tenant(
            db,
            TenantCreate(name=args.name, email=args.email, slug=args.slug, plan=args.plan),
            settings.api_base_url,
        )
    for key, value in tenant.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()

