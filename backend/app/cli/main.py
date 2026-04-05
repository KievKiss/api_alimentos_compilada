import argparse
from pathlib import Path

from backend.app.db.session import SessionLocal
from backend.app.repositories.auth_repository import AuthRepository
from backend.app.schemas.imports import (
    OpenFoodFactsBatchImportRequest,
    OpenFoodFactsImportRequest,
    SyncRequest,
    TACOBatchImportRequest,
    TACOImportRequest,
    TBCABatchImportRequest,
    TBCAImportRequest,
    USDABatchImportRequest,
    USDAImportRequest,
)
from backend.app.services.auth_service import AuthService
from backend.app.services.import_service import ImportService
from backend.app.services.seed_service import SeedService



def _read_lines(file_path: str) -> list[str]:
    return [line.strip() for line in Path(file_path).read_text(encoding='utf-8').splitlines() if line.strip()]



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Nutrition backend CLI')
    subparsers = parser.add_subparsers(dest='command', required=True)
    subparsers.add_parser('bootstrap-admin')
    subparsers.add_parser('seed')

    off_search = subparsers.add_parser('import-off-search')
    off_search.add_argument('--query', required=True)
    off_search.add_argument('--page', type=int, default=1)
    off_search.add_argument('--page-size', type=int, default=20)

    off_barcode = subparsers.add_parser('import-off-barcode')
    off_barcode.add_argument('--barcode', required=True)

    off_file = subparsers.add_parser('import-off-file')
    off_file.add_argument('--file', required=True)
    off_file.add_argument('--mode', choices=['query', 'barcode'], default='query')
    off_file.add_argument('--page-size', type=int, default=20)

    tbca_search = subparsers.add_parser('import-tbca-search')
    tbca_search.add_argument('--query', required=True)
    tbca_search.add_argument('--page-size', type=int, default=10)

    tbca_file = subparsers.add_parser('import-tbca-file')
    tbca_file.add_argument('--file', required=True)
    tbca_file.add_argument('--page-size', type=int, default=10)

    taco_search = subparsers.add_parser('import-taco-search')
    taco_search.add_argument('--query', required=True)
    taco_search.add_argument('--page-size', type=int, default=10)

    taco_file = subparsers.add_parser('import-taco-file')
    taco_file.add_argument('--file', required=True)
    taco_file.add_argument('--page-size', type=int, default=10)

    usda_search = subparsers.add_parser('import-usda-search')
    usda_search.add_argument('--query', required=True)
    usda_search.add_argument('--page-size', type=int, default=20)

    usda_file = subparsers.add_parser('import-usda-file')
    usda_file.add_argument('--file', required=True)
    usda_file.add_argument('--page-size', type=int, default=20)

    retry_job = subparsers.add_parser('retry-job')
    retry_job.add_argument('--job-id', type=int, required=True)

    retry_failed = subparsers.add_parser('retry-failed-jobs')
    retry_failed.add_argument('--limit', type=int, default=20)

    sync_cmd = subparsers.add_parser('sync')
    sync_cmd.add_argument('--brazilian-query', default='arroz branco cozido')
    sync_cmd.add_argument('--off-query', default='protein bar')
    sync_cmd.add_argument('--usda-query', default='apple')
    sync_cmd.add_argument('--tbca-page-size', type=int, default=10)
    sync_cmd.add_argument('--taco-page-size', type=int, default=10)
    sync_cmd.add_argument('--off-page-size', type=int, default=20)
    sync_cmd.add_argument('--usda-page-size', type=int, default=20)
    return parser



def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    db = SessionLocal()
    try:
        service = ImportService(db)
        if args.command == 'bootstrap-admin':
            admin = AuthService(AuthRepository(db)).bootstrap_admin()
            print(f'Admin ready: {admin.username}')
        elif args.command == 'seed':
            SeedService(db).seed()
            print('Seed completed.')
        elif args.command == 'import-off-search':
            job, foods = service.import_open_food_facts(
                OpenFoodFactsImportRequest(query=args.query, page=args.page, page_size=args.page_size)
            )
            print(f'Open Food Facts import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'import-off-barcode':
            food = service.fetch_open_food_facts_barcode(args.barcode)
            print(f'Fetched food: {food.name if food else "not found"}')
        elif args.command == 'import-off-file':
            entries = _read_lines(args.file)
            payload = (
                OpenFoodFactsBatchImportRequest(barcodes=entries, page_size=args.page_size)
                if args.mode == 'barcode'
                else OpenFoodFactsBatchImportRequest(queries=entries, page_size=args.page_size)
            )
            job, foods = service.import_open_food_facts_batch(payload)
            print(f'Open Food Facts file import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'import-tbca-search':
            job, foods = service.import_tbca(TBCAImportRequest(query=args.query, page_size=args.page_size))
            print(f'TBCA import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'import-tbca-file':
            entries = _read_lines(args.file)
            job, foods = service.import_tbca_batch(TBCABatchImportRequest(queries=entries, page_size=args.page_size))
            print(f'TBCA file import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'import-taco-search':
            job, foods = service.import_taco(TACOImportRequest(query=args.query, page_size=args.page_size))
            print(f'TACO import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'import-taco-file':
            entries = _read_lines(args.file)
            job, foods = service.import_taco_batch(TACOBatchImportRequest(queries=entries, page_size=args.page_size))
            print(f'TACO file import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'import-usda-search':
            job, foods = service.import_usda(USDAImportRequest(query=args.query, page_size=args.page_size))
            print(f'USDA import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'import-usda-file':
            entries = _read_lines(args.file)
            job, foods = service.import_usda_batch(USDABatchImportRequest(queries=entries, page_size=args.page_size))
            print(f'USDA file import finished: job={job.id} foods={len(foods)}')
        elif args.command == 'retry-job':
            job, foods = service.retry_job(args.job_id)
            print(f'Retry finished: job={job.id} foods={len(foods)}')
        elif args.command == 'retry-failed-jobs':
            stats = service.retry_failed_jobs(limit=args.limit)
            print(f'Retry stats: {stats}')
        elif args.command == 'sync':
            stats = service.sync(
                SyncRequest(
                    brazilian_query=args.brazilian_query,
                    open_food_facts_query=args.off_query,
                    usda_query=args.usda_query,
                    tbca_page_size=args.tbca_page_size,
                    taco_page_size=args.taco_page_size,
                    off_page_size=args.off_page_size,
                    usda_page_size=args.usda_page_size,
                )
            )
            print(f'Sync stats: {stats}')
    finally:
        db.close()


if __name__ == '__main__':
    main()
