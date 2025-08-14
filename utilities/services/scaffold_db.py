# File: utilities/services/scaffold_db.py
import os
import re
from utilities.system.run_command import run_command

class DbScaffolder:
    """
    Reverse‑engineers una base de datos existente en modelos EF Core
    e integra las entidades y el DbContext en la estructura Clean Architecture.
    """
    def __init__(
        self,
        connection_string: str,
        provider: str,
        project_root: str,
        context_name: str = 'AppDbContext',
        tables: list[str] = None,
        schemas: list[str] = None,
        overwrite: bool = True
    ):
        self.connection_string = connection_string
        self.provider = provider
        self.project_root = project_root
        self.context_name = context_name
        self.tables = tables or []
        self.schemas = schemas or []
        self.overwrite = overwrite

    def scaffold(self):
        # Genera los POCOs y el DbContext en Infrastructure/Persistence
        infra_persistence = os.path.join(self.project_root, 'Infrastructure', 'Persistence')
        entities_dir = os.path.join(infra_persistence, 'Entities')
        os.makedirs(entities_dir, exist_ok=True)

        cmd_parts = [
            'dotnet ef dbcontext scaffold',
            f'"{self.connection_string}"',
            self.provider,
            f'--context {self.context_name}',
            f'--output-dir {entities_dir}',
            f'--context-dir {infra_persistence}',
        ]
        if self.overwrite:
            cmd_parts.append('--force')
        for table in self.tables:
            cmd_parts.append(f'--table {table}')
        for schema in self.schemas:
            cmd_parts.append(f'--schema {schema}')

        cmd = ' '.join(cmd_parts)
        print(f"[Scaffolder] Ejecutando: {cmd}")
        run_command(cmd)

    def distribute_entities(self):
        """
        Mueve las entidades generadas desde Infrastructure a Domain/Entities,
        actualiza sus namespaces y limpia la carpeta vacía.
        """
        infra_entities_dir = os.path.join(
            self.project_root, 'Infrastructure', 'Persistence', 'Entities'
        )
        domain_entities_dir = os.path.join(
            self.project_root, 'Domain', 'Entities'
        )
        os.makedirs(domain_entities_dir, exist_ok=True)

        base_ns = self._base_namespace()
        for filename in os.listdir(infra_entities_dir):
            if filename.endswith('.cs'):
                src = os.path.join(infra_entities_dir, filename)
                dst = os.path.join(domain_entities_dir, filename)
                with open(src, 'r', encoding='utf-8') as f:
                    content = f.read()
                # Actualiza el namespace a Domain.Entities
                content = re.sub(
                    r'namespace\s+[\w\.]+',
                    f'namespace {base_ns}.Domain.Entities',
                    content
                )
                with open(dst, 'w', encoding='utf-8') as f:
                    f.write(content)
                os.remove(src)

        # Elimina la carpeta si queda vacía
        if not os.listdir(infra_entities_dir):
            os.rmdir(infra_entities_dir)

    def _base_namespace(self) -> str:
        # Deriva el namespace base a partir del nombre de la carpeta raíz
        return os.path.basename(os.path.abspath(self.project_root))
