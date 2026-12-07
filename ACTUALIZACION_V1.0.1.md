# Flower Catalog V1.0.1 — Galería de productos

## Actualizar una instalación V1.0 existente (sin SSH)
1. Realiza una copia de seguridad de MySQL y de Cellar (si se usa). Conserva la versión anterior del código en GitHub.
2. Extrae el ZIP UPDATE. Abre el repositorio existente de Flower Catalog y selecciona Add file → Upload files. Arrastra los archivos y carpetas interiores respetando las rutas; no subas el ZIP ni una carpeta contenedora. Confirma los reemplazos con un commit en la rama desplegada (normalmente main).
3. Conserva tu aplicación, MySQL, bucket, credenciales y variables actuales. No vuelvas a ejecutar el instalador. No borres tablas ni objetos. Verifica que CC_PRE_RUN_HOOK siga siendo `python manage.py migrate --noinput && python manage.py collectstatic --noinput` (sin comillas al editar individualmente), o que esté configurada la tarea equivalente de Django, pero no ambos. El código incluye una migración aditiva `core.0002_productmedia`.
4. Si no se despliega automáticamente, inicia un Restart/Redeploy en Clever Cloud. Comprueba en Logs la migración 0002 y el inicio exitoso del servidor. Abre /health/ y /panel/. Si el navegador conserva la versión anterior, recarga con Ctrl+F5.
5. En Productos → Nuevo producto o Editar, selecciona varias imágenes o arrástralas al área de carga. La primera es la portada. Utiliza Portada, flechas de orden y × para quitar una foto de la galería. Guarda el producto y espera confirmación. Verifica el INDEX público y la galería ampliada. Prueba con 2 imágenes antes de subir una colección completa.

## Almacenamiento y compatibilidad
- Hasta 8 fotografías por producto, JPG/PNG/WEBP, hasta 10 MB por archivo de origen; se comprimen en el navegador a un máximo de 1400 px en el lado mayor y el servidor acepta hasta 3 MB por foto procesada.
- Las nuevas fotografías se cargan individualmente y se referencian por URL. Si CELLAR_BUCKET está configurado, se almacenan en ese bucket con credenciales vinculadas. Si no se usa Cellar, se guardan en una nueva tabla MySQL de imágenes. No se cambia la ubicación de los archivos antiguos. La migración no modifica registros históricos.
- Si falla Cellar, el sistema indica un error sin dar por realizada la carga. Comprueba el bucket y las credenciales, no desactives Cellar si ya tienes imágenes allí. Consulta Logs para conocer la excepción.
- Las fotos V1.0 siguen siendo válidas como portada; las galerías nuevas mantienen compatibilidad de lectura con el formato antiguo. Los datos de pedidos, clientes, inventario y configuración no se reemplazan al actualizar el código. Quitar una foto de la galería no elimina físicamente su archivo; los archivos no asociados pueden requerir una limpieza futura controlada.
- No regreses al código V1.0 una vez que hayas guardado galerías: el formato de listas no es compatible con el código anterior. Si necesitas revertir, restaura de manera coordinada la copia de seguridad previa y el código anterior; evita perder cambios posteriores.
- El límite global del documento JSON existente sigue vigente para registros e imágenes antiguas incrustadas. No se transforma el sistema en multiempresa ni se amplía el resto de módulos.

## Verificación
Se ejecutaron compilación Python, comprobación sintáctica JS y pruebas de dominio para imágenes antiguas, galerías, portada, límite y ausencia de imágenes. Django no está instalado en el entorno de generación y Chromium bloqueó la navegación de prueba, por lo que las pruebas completas de subida y visualización, MySQL y Cellar quedan pendientes en tu instalación. Se incluyen pruebas Django para autenticación, carga, deduplicación y validación. No se ha identificado la causa exacta del fallo original sin Logs del servidor.
