# File: utilities/services/generator.py
import os
from utilities.filesystem import write_file

class Generator:
    def __init__(self, config, model=None):
        self.config = config
        self.model = model or {}
        # Para el flujo reverse‑scaffold, tomamos las tablas definidas en el JSON
        self.tables = getattr(config.db, 'tables', [])
        # Rutas base de cada capa
        self.app_dir = os.path.join(config.paths.project_root, 'Application')
        self.infra_dir = os.path.join(
            config.paths.project_root,
            'Infrastructure',
            'Persistence',
            'Repositories'
        )
        self.base_ns = config.base_namespace

    def generate_all(self):
        # ... otros pasos del generador ...
        self.generate_repositories()

    def generate_repositories(self):
        """
        Genera:
          1) Una interfaz genérica IRepository<T>.
          2) Una clase base EFRepositoryBase<T>.
          3) Una interfaz y una implementación por cada tabla definida en config.db.tables.
        """
        # Asegurar carpetas
        repo_if_dir = os.path.join(self.app_dir, 'Interfaces', 'Repositories')
        os.makedirs(repo_if_dir, exist_ok=True)
        os.makedirs(self.infra_dir, exist_ok=True)

        # 1) IRepository<T>
        repo_if_code = f"""using System;
using System.Collections.Generic;
using System.Threading.Tasks;

namespace {self.base_ns}.Application.Interfaces.Repositories
{{
    public interface IRepository<T> where T : class
    {{
        Task<T?> GetByIdAsync(Guid id);
        Task<List<T>> ListAsync();
        Task AddAsync(T entity);
        void UpdateAsync(T entity);
        Task DeleteAsync(T entity);
    }}
}}
"""
        write_file(os.path.join(repo_if_dir, 'IRepository.cs'), repo_if_code)

        # 2) EFRepositoryBase<T>
        repo_base_code = f"""using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using {self.base_ns}.Application.Interfaces.Repositories;
using {self.base_ns}.Infrastructure.Persistence;

namespace {self.base_ns}.Infrastructure.Persistence.Repositories
{{
    public class EFRepositoryBase<T> : IRepository<T> where T : class
    {{
        protected readonly AppDbContext _context;
        protected readonly DbSet<T> _dbSet;

        public EFRepositoryBase(AppDbContext context)
        {{
            _context = context;
            _dbSet = context.Set<T>();
        }}

        public async Task<T?> GetByIdAsync(Guid id) =>
            await _dbSet.FindAsync(id);

        public async Task<IEnumerable<T>> ListAsync() =>
            await _dbSet.ToListAsync();

        public async Task AddAsync(T entity)
        {{
            await _dbSet.AddAsync(entity);
            await _context.SaveChangesAsync();
        }}

        public async Task UpdateAsync(T entity)
        {{
            _dbSet.Update(entity);
            await _context.SaveChangesAsync();
        }}

        public async Task DeleteAsync(T entity)
        {{
            _dbSet.Remove(entity);
            await _context.SaveChangesAsync();
        }}
    }}
}}
"""
        write_file(os.path.join(self.infra_dir, 'EFRepositoryBase.cs'), repo_base_code)

        # 3) Repositorios específicos a partir de config.db.tables
        for table in self.tables:
            entity = table  # asume que el nombre de la tabla coincide con el nombre de la entidad
            # Interfaz concreta
            iface_code = f"""using {self.base_ns}.Domain.Entities;

namespace {self.base_ns}.Application.Interfaces.Repositories
{{
    public interface I{entity}Repository : IRepository<{entity}>
    {{
        // Métodos específicos de {entity} (opcional)
    }}
}}
"""
            write_file(os.path.join(repo_if_dir, f'I{entity}Repository.cs'), iface_code)

            # Implementación EF Core
            impl_code = f"""using {self.base_ns}.Application.Interfaces.Repositories;
using {self.base_ns}.Domain.Entities;
using {self.base_ns}.Infrastructure.Persistence;

namespace {self.base_ns}.Infrastructure.Persistence.Repositories
{{
    public class {entity}Repository : EFRepositoryBase<{entity}>, I{entity}Repository
    {{
        public {entity}Repository(AppDbContext context) : base(context) {{ }}
        // Implementación de métodos específicos (opcional)
    }}
}}
"""
            write_file(os.path.join(self.infra_dir, f'{entity}Repository.cs'), impl_code)
