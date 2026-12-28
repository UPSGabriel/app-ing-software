# Guía de instalación, respaldo y restauración

## Requisitos del equipo servidor
- Windows 10/11 de 64 bits.
- Docker Desktop instalado y ejecutándose.
- Git instalado.
- Acceso a la red LAN del minimercado.
- Espacio disponible para base de datos y respaldos.

## Primera instalación
1. Clonar el repositorio privado y cambiar a la rama feat/fastapi-backend.
2. Abrir PowerShell en la carpeta del proyecto.
3. Ejecutar Set-ExecutionPolicy -Scope Process Bypass.
4. Ejecutar .\scripts\start.ps1.
5. En el primer arranque, crear el usuario Administrador cuando el script lo solicite.
6. Abrir http://localhost:8000/docs y comprobar el endpoint /api/v1/health.

El script crea .env si no existe y reemplaza secretos vacíos o de ejemplo por valores aleatorios; inicia PostgreSQL, construye la API, aplica migraciones y prepara datos iniciales. No compartir ni subir el archivo .env.

Desde otra estación de la LAN, abrir http://IP_DEL_SERVIDOR:8000/docs. Permitir el puerto TCP 8000 únicamente en el perfil de red privada de Windows. PostgreSQL se publica solo en 127.0.0.1 y no debe exponerse a otros equipos. Si se integra un frontend en otro origen, registrar su URL exacta en CORS_ORIGINS dentro de .env.

## Operación diaria
- Abrir Docker Desktop antes de iniciar el sistema.
- Si los contenedores no están activos, ejecutar .\scripts\start.ps1.
- Revisar los registros con .\scripts\logs.ps1.
- Detener con .\scripts\stop.ps1. Esta operación conserva el volumen de datos.

## Respaldo diario
1. Definir BACKUP_DIR en .env. Puede ser una carpeta relativa al repositorio o una ruta absoluta, por ejemplo D:\Backups\SGM.
2. Ejecutar .\scripts\backup_db.ps1 para un respaldo manual.
3. Ejecutar PowerShell como Administrador y registrar .\scripts\install_backup_task.ps1 para programar el respaldo diario a las 02:00.
4. Comprobar periódicamente que los archivos existen y que el equipo/volumen externo está disponible.
5. Conservar los respaldos durante siete años según la política de la SRS.

## Restauración
1. Seleccionar un archivo .dump conocido y verificar su fecha.
2. Ejecutar .\scripts\restore_db.ps1 -BackupFile "nombre_archivo.dump".
3. Confirmar escribiendo RESTAURAR.
4. Esperar a que la API se reinicie.
5. Comprobar /api/v1/health y validar registros clave.
6. Registrar el tiempo total de recuperación. La meta de menos de 30 minutos solo se considera demostrada después de una prueba cronometrada.

**Advertencia:** la restauración reemplaza los datos actuales. No ejecutar sobre el local operativo sin autorización y respaldo previo.
