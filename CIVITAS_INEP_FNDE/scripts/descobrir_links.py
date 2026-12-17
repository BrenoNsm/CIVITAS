#!/usr/bin/env python3
"""Discover public static catalog links; no data downloads or persistence."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, urldefrag
from urllib.request import Request, build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parents[1]
HOSTS = {"www.gov.br", "gov.br", "download.inep.gov.br",
         "www.fnde.gov.br", "fnde.gov.br", "webservice.fnde.gov.br", "dados.gov.br"}
EXT = re.compile(r"\.(zip|gz|csv|xlsx|xls|ods|txt|parquet)$", re.I)
LIMIT = 8 * 1024 * 1024


def permitido(url):
    p = urlsplit(url)
    try:
        return (p.scheme == "https" and p.hostname in HOSTS
                and p.port in (None, 443) and not p.username and not p.password)
    except ValueError:
        return False


class RedirecionamentoSeguro(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not permitido(urljoin(req.full_url, newurl)):
            raise ValueError("Redirecionamento fora da lista de domínios autorizados")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors = []
        self.active = None
        self.section = ""
        self.heading = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"h1", "h2", "h3", "h4"}:
            self.heading = []
        if tag == "a" and attrs.get("href"):
            title = attrs.get("title") or attrs.get("aria-label") or ""
            self.active = [attrs["href"], [title], self.section]

    def handle_data(self, data):
        if self.active is not None:
            self.active[1].append(data)
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.active is not None:
            self.anchors.append(self.active)
            self.active = None
        if tag in {"h1", "h2", "h3", "h4"} and self.heading is not None:
            self.section = " ".join(" ".join(self.heading).split())
            self.heading = None


def extrair(html, base):
    parser = Links()
    parser.feed(html)
    out = {}
    for href, parts, section in parser.anchors:
        try:
            url, _ = urldefrag(urljoin(base, href))
            if not permitido(url):
                continue
            path = unquote(urlsplit(url).path)
        except ValueError:
            continue
        label = " ".join(" ".join(parts).split())
        if EXT.search(path):
            kind = "arquivo_candidato"
        elif ("/inep/" in path and any(x in path for x in
              ("/dados-abertos/", "/ideb/resultados/"))) or (
              "/plataforma-antonieta-de-barros/" in path):
            kind = "pagina_intermediaria_candidata"
        else:
            continue
        years = sorted(set(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)",
                                     " ".join((path, label, section)))))
        out.setdefault(url, dict(url=url, tipo=kind, texto=label,
                                 secao=section, anos_candidatos=years))
    return list(out.values())


def consultar(url):
    if not permitido(url):
        raise ValueError("URL não autorizada")
    opener = build_opener(RedirecionamentoSeguro())
    req = Request(url, headers={"User-Agent": "CIVITAS-catalog-discovery/0.1",
                                "Accept": "text/html,application/xhtml+xml"})
    with opener.open(req, timeout=30) as res:
        media = res.headers.get_content_type()
        if media not in ("text/html", "application/xhtml+xml"):
            raise ValueError("Resposta não é HTML: " + media)
        raw = res.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Catálogo excede limite de leitura")
        html = raw.decode(res.headers.get_content_charset() or "utf-8", errors="replace")
        return res.geturl(), res.status, html


def main():
    sources = json.loads((ROOT / "fontes.json").read_text(encoding="utf-8"))["fontes"]
    choices = {s["id"]: s["catalogo"] for s in sources
               if s["tipo"] in ("catalogo_arquivo", "catalogo_arquivo_dinamico")}
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fonte", choices=sorted(choices))
    args = ap.parse_args()
    result = {"fonte": args.fonte, "catalogo": choices[args.fonte],
              "validacao_download": False, "links": []}
    code = 0
    try:
        final, http, html = consultar(result["catalogo"])
        result.update(url_final=final, http_status=http, links=extrair(html, final))
        result["arquivos_candidatos"] = sum(x["tipo"] == "arquivo_candidato"
                                            for x in result["links"])
        result["status"] = ("links_identificados" if result["arquivos_candidatos"]
                            else "sem_arquivos_diretos_descobrir_paginas_ou_interface")
        if not result["arquivos_candidatos"]:
            code = 2
    except Exception as exc:
        result.update(status="falha_descoberta", erro=str(exc))
        code = 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
