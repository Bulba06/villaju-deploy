"""Ponto de entrada WSGI para producao (SaveInCloud/Jelastic).

O servidor de aplicacao (gunicorn via UvicornWorker) importa este modulo.
O run.py - servidor de desenvolvimento com TLS autoassinado - NAO e usado
em producao: quem termina o TLS e o balanceador Nginx da plataforma.

Responsabilidades deste arquivo:
  1. Carregar o .env (python-dotenv), como faz o run.py em desenvolvimento.
  2. Aplicar o ProxyFix para que o Flask reconheca HTTPS via X-Forwarded-*.
  3. Endurecer os cookies de sessao.
  4. Expor o adaptador ASGI para o engine da plataforma (UvicornWorker).
"""

import pathlib

from dotenv import load_dotenv

# Carrega o .env ANTES de importar a aplicacao: a classe Configuracao le
# os.environ, e as variaveis precisam estar la nesse momento.
RAIZ = pathlib.Path(__file__).resolve().parent
load_dotenv(RAIZ / ".env")

from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app

# Monta a aplicacao usando a factory.
aplicacao = create_app()

# O Nginx (balanceador) termina o HTTPS e encaminha por HTTP interno,
# adicionando os cabecalhos X-Forwarded-*. O ProxyFix faz o Flask confiar
# nesses cabecalhos (1 proxy na frente).
aplicacao.wsgi_app = ProxyFix(
    aplicacao.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1
)

# mod_wsgi/gunicorn procuram por um objeto chamado "application".
application = aplicacao


if __name__ == "__main__":
    import os

    porta = int(os.environ.get("PORT", "8080"))
    application.run(host="0.0.0.0", port=porta)


# ---------------------------------------------------------------------------
# Adaptador WSGI->ASGI para o engine de producao.
#
# O Python Engine do SaveInCloud/Jelastic usa UvicornWorker (ASGI). O Flask
# e WSGI. O WsgiToAsgi faz a ponte. A variavel APP_MODULE do painel deve
# apontar para wsgi:asgi_app.
# ---------------------------------------------------------------------------
from asgiref.wsgi import WsgiToAsgi

asgi_app = WsgiToAsgi(application)
