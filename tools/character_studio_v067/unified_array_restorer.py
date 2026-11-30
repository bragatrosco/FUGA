import hashlib
import numpy as np

from pathlib import Path

class ArrayRestorationError(RuntimeError):
    pass

class UnifiedArrayRestorer:

    def __init__(self, configuracao, pacote):

        self.configuracao = configuracao
        self.pacote = Path(pacote).resolve()

        self.arrays = {}
        self.bases = {}
        self.arquivos_verificados = set()

    @staticmethod
    def exigir(condicao, mensagem):

        if not condicao:
            raise ArrayRestorationError(mensagem)

    @staticmethod
    def digest_array(a):

        h = hashlib.sha256()

        with np.nditer(
            a,
            flags=[
                "external_loop",
                "buffered",
                "zerosize_ok"
            ],
            op_flags=["readonly"],
            order="C",
            buffersize=131072
        ) as it:

            for bloco in it:
                h.update(
                    bloco.tobytes(order="C")
                )

        return h.hexdigest()

    def verificar_arquivo(self, registro):

        arquivo = (
            self.pacote / registro["arquivo"]
        ).resolve()

        self.exigir(
            arquivo.is_relative_to(self.pacote),
            "Arquivo fora do pacote"
        )

        h = hashlib.sha256()

        with arquivo.open("rb") as f:

            for bloco in iter(
                lambda: f.read(1048576), b""
            ):
                h.update(bloco)

        self.exigir(
            h.hexdigest() == registro["sha256"],
            "SHA256 divergente: " + str(arquivo)
        )

        self.arquivos_verificados.add(
            registro["arquivo"]
        )

        return arquivo

    def carregar(self, registro, mmap=False):

        arquivo = self.verificar_arquivo(
            registro
        )

        a = np.load(
            arquivo,
            allow_pickle=False,
            mmap_mode="r" if mmap else None
        )

        self.exigir(
            isinstance(a, np.ndarray)
            and not a.dtype.hasobject,
            "Array nao suportado"
        )

        return a

    def validar_metadados(self, a, registro):

        criterios = {
            "shape":
                list(a.shape) == registro["shape"],

            "strides":
                list(a.strides) == registro["strides"],

            "dtype":
                str(a.dtype) == registro["dtype"],

            "owndata":
                bool(a.flags.owndata)
                == registro["owndata"],

            "writeable":
                bool(a.flags.writeable)
                == registro["writeable"]
        }

        self.exigir(
            all(criterios.values()),
            "Metadados divergentes: " + str(criterios)
        )

        return criterios

    def reconstruir_base(self, ref):

        if ref in self.bases:
            return self.bases[ref]

        item = self.configuracao["bases"][ref]

        self.exigir(
            item["owndata"],
            "Base terminal nao proprietaria"
        )

        base = self.carregar(item)

        base.setflags(
            write=item["writeable"]
        )

        self.validar_metadados(base, item)

        self.exigir(
            self.digest_array(base)
            == item["sha256_conteudo"],
            "Conteudo da base divergente"
        )

        self.bases[ref] = base

        return base

    def reconstruir_array(self, ref):

        if ref in self.arrays:
            return self.arrays[ref]

        item = self.configuracao["arrays"][ref]

        politica = item["politica"]

        if politica == "BUFFER_PROPRIO":

            a = self.carregar(
                item["fonte_canonica"]
            )

            a.setflags(
                write=item["writeable"]
            )

        elif politica == "VIEW_BASE_PRESERVADA":

            r = item["reconstrucao"]

            self.exigir(
                len(r["cadeia_base"]) == 1,
                "Cadeia de bases nao suportada"
            )

            base = self.reconstruir_base(
                r["base_direta"]
            )

            a = np.ndarray(
                shape=tuple(item["shape"]),
                dtype=np.dtype(item["dtype"]),
                buffer=base,
                offset=r["deslocamento_bytes"],
                strides=tuple(item["strides"])
            )

            a.setflags(
                write=item["writeable"]
            )

            self.exigir(
                a.base is base,
                "Identidade da base divergente"
            )

            deslocamento = (
                a.__array_interface__["data"][0]
                - base.__array_interface__["data"][0]
            )

            self.exigir(
                deslocamento == r["deslocamento_bytes"],
                "Deslocamento divergente"
            )

            self.exigir(
                not a.size or np.shares_memory(
                    a, base, max_work=10000
                ),
                "Compartilhamento de buffer divergente"
            )

            self.exigir(
                self.digest_array(a)
                == r["sha256_conteudo"],
                "Conteudo da view divergente"
            )

        else:
            raise ArrayRestorationError(
                "Politica desconhecida"
            )

        self.validar_metadados(a, item)

        self.arrays[ref] = a

        return a

    def resolver(self, grafo, ref):

        array_id = self.configuracao[
            "referencias"
        ][grafo][ref]

        return self.reconstruir_array(array_id)

    def validar_fontes(self, ref):

        item = self.configuracao["arrays"][ref]

        a = self.reconstruir_array(ref)

        esperado = self.digest_array(a)

        fontes_ok = 0

        for fonte in item["fontes"]:

            original = self.carregar(
                fonte, mmap=True
            )

            try:

                self.exigir(
                    original.shape == a.shape
                    and original.dtype == a.dtype
                    and original.nbytes == a.nbytes,
                    "Estrutura da fonte divergente"
                )

                self.exigir(
                    self.digest_array(original)
                    == esperado,
                    "Conteudo da fonte divergente"
                )

                fontes_ok += 1

            finally:
                del original

        return fontes_ok

    def liberar(self):

        self.arrays.clear()
        self.bases.clear()

    def auditar_identidade(self, ref):

        item = self.configuracao["arrays"][ref]

        a = self.reconstruir_array(ref)

        return all(
            self.resolver(
                r["grafo"], r["ref"]
            ) is a
            for r in item["referencias"]
        )
