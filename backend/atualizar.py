"""Processo independente para a coleta diária em Boa Vista."""
import logging
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from .importar import build
from .educacao import connect as education_connect, register as register_education, discover as discover_education

ZONE = ZoneInfo('America/Boa_Vista')


def next_run(now):
    target = now.replace(hour=3, minute=0, second=0, microsecond=0)
    return target if now < target else target + timedelta(days=1)


def run():
    logging.basicConfig(filename='importacao.log',level=logging.INFO,
                        format='%(asctime)s %(message)s')
    while True:
        now = datetime.now(ZONE)
        target = next_run(now)
        logging.info('Próxima coleta %s',target)
        time.sleep((target-now).total_seconds())
        try:
            build(online=True)
        except Exception:
            logging.exception('Falha na coleta diária. Base anterior mantida.')
        try:
            with education_connect() as db:
                register_education(db)
                # Somente catálogos: downloads grandes exigem escolha explícita do ano.
                for source in ('inep_censo_escolar', 'inep_ideb', 'inep_saeb',
                               'inep_sinopses', 'inep_indicadores', 'inep_microdados'):
                    try:
                        discover_education(db, source)
                    except Exception:
                        logging.exception('Falha ao descobrir %s', source)
        except Exception:
            logging.exception('Falha no catálogo educacional')


if __name__=='__main__':
    run()
