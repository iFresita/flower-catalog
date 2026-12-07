# Flower Catalog Business Suite — V1.0.1

Paquete inicial de instalación desde cero basado en el prototipo V6. **Candidato de instalación, no validado aún en producción.** Una instalación por negocio, sin multi-tenancy ni facturación de suscripciones. Interfaz en español, soles peruanos y zona horaria America/Lima.

## Qué incluye
- Catálogo público responsive: búsqueda, filtros combinados por ocasión, flor, precio y ofertas, fichas de producto, ampliación de foto, footer, información del negocio y consulta directa a WhatsApp.
- Panel Control Total: ventas registradas, cobros acumulados y pendientes por pedido, ticket promedio, margen estimado, gráficos, calendario y alertas de stock. Refresco del dashboard cada 15 segundos cuando está abierto y sin ediciones pendientes.
- Productos: alta, edición, publicación/ocultación, descripción, precio actual/anterior, categorías y etiquetas. Galería de hasta 8 fotografías directamente en Productos.
- Pedidos: registro de un arreglo por pedido con cantidad, horario, estado y cobro acumulado. Costos históricos conservados. No hay carrito o pedidos automáticos desde WhatsApp.
- Recetas, alta y ajustes de insumos, costos, margen, clientes particulares/corporativos y reportes básicos.
- Configuración de marca, colores, logotipo, favicon, fotografías, datos comerciales, WhatsApp, enlaces sociales y textos del footer.
- Instalador web protegido por código privado; autenticación de administrador, CSRF, validación de datos y control de revisiones para evitar sobrescrituras concurrentes.
- Persistencia con Django y MySQL (documento JSON versionado por negocio); SQLite solo para pruebas locales. Almacenamiento de imágenes en base de datos o Cellar opcional.

## Instalación en GitHub y Clever Cloud (sin SSH)
1. Descomprime el ZIP. Crea un repositorio privado en GitHub y sube el **contenido** de la carpeta, de forma que `manage.py` y `requirements.txt` queden en la raíz. Incluye archivos ocultos como `.gitignore`; no subas claves reales ni `.env`.
2. En Clever Cloud crea una aplicación Python desde el repositorio. Crea un add-on MySQL y vincúlalo a la aplicación. Comprueba que aparezcan `MYSQL_ADDON_HOST`, `MYSQL_ADDON_PORT`, `MYSQL_ADDON_DB`, `MYSQL_ADDON_USER`, `MYSQL_ADDON_PASSWORD`. No inventes ni copies credenciales de otras aplicaciones.
3. En Environment variables configura los valores de `.env.example` individualmente. En `DJANGO_ALLOWED_HOSTS` escribe el hostname real sin `https://` ni barra; en `DJANGO_CSRF_TRUSTED_ORIGINS` escribe el origen HTTPS completo. Para un dominio adicional usa listas separadas por coma. Genera una clave aleatoria distinta para `DJANGO_SECRET_KEY` (mínimo 40 caracteres) y `FLOWER_SETUP_TOKEN` (mínimo 24 caracteres), por ejemplo con un gestor de contraseñas. No publiques estas claves. Mantén DEBUG=0.
4. Configura `CC_PYTHON_VERSION=3.12`, `CC_PYTHON_BACKEND=gunicorn`, `CC_PYTHON_MODULE=flower.wsgi:application`, `CC_PRE_RUN_HOOK=python manage.py migrate --noinput && python manage.py collectstatic --noinput`. Si el panel de Clever Cloud ofrece otra versión compatible de Python, revisa sus requisitos antes de cambiarla. La instalación de mysqlclient requiere las bibliotecas de desarrollo de MySQL en el entorno de compilación.
5. Opcional: vincula Cellar y crea un bucket privado exclusivo del negocio. Define `CELLAR_BUCKET` con su nombre exacto. Comprueba `CELLAR_ADDON_HOST`, `CELLAR_ADDON_KEY_ID`, `CELLAR_ADDON_KEY_SECRET` (o define `CELLAR_ENDPOINT` si necesitas indicar la URL explícita). Sin `CELLAR_BUCKET`, las imágenes se guardan como datos codificados en MySQL. Para producción se recomienda Cellar y una política de backup. No uses un bucket compartido con datos ajenos. No borres objetos que estén en uso.
6. Despliega y revisa los Logs. Las migraciones y collectstatic deben terminar correctamente. Verifica `/health/`. Si aparece error de compilación, consulta la primera excepción del log y comprueba la versión de Python y dependencias del sistema, no solo el mensaje final.
7. Abre `https://TU-DOMINIO/instalar/`. Escribe nombre comercial, código privado `FLOWER_SETUP_TOKEN`, usuario y contraseña de al menos 12 caracteres. Elige si deseas cargar tres arreglos ilustrativos de prueba (no inventario real). El instalador se cierra al existir un administrador. Retira `FLOWER_SETUP_TOKEN` del entorno después de instalar.
8. Ingresa a `/panel/` y abre Configuración. Completa nombre, logotipo, favicon, WhatsApp (código de país + número, solo dígitos), dirección, horario, redes, colores y textos. Guarda y espera confirmación de guardado en servidor. Crea productos en Productos, asigna categorías/etiquetas, y carga sus fotografías en el mismo formulario de Productos. Configura recetas e insumos antes de registrar ventas.
9. Abre `/` desde una ventana privada para verificar que el catálogo público no requiere autenticación, que no se muestran datos privados y que el botón WhatsApp abre el número correcto. El cliente debe enviar el mensaje desde WhatsApp; no hay integración automática ni recepción de mensajes en el panel.

Documentación de referencia: https://www.clever-cloud.com/developers/doc/ y https://engineering.clever-cloud.com/blog/engineering/2021/05/04/how-to-deploy-apache-superset-on-clever-cloud/ . Los nombres de controles en la consola pueden variar.

## Prueba local (opcional)
Con Python 3.12 y las dependencias del sistema necesarias para mysqlclient, instala `pip install -r requirements.txt`. Define en tu entorno `DJANGO_DEBUG=1`, `FLOWER_SETUP_TOKEN` aleatorio de 24 o más caracteres y ejecuta `python manage.py migrate`, `python manage.py runserver`. Abre http://127.0.0.1:8000/instalar/. Django no lee `.env` automáticamente: configúralo en tu entorno. Nunca uses DEBUG en un servicio público.

## Rutas
- `/`: catálogo público
- `/panel/`: panel protegido
- `/instalar/`: alta del primer administrador
- `/ingresar/`: inicio de sesión
- `/health/`: comprobación del proceso HTTP

## Verificaciones antes de uso real
- Ejecuta `python manage.py check --deploy`, `python manage.py test core` y prueba el alta del administrador y el cierre de sesión.
- Registra un insumo, cliente, producto, receta y pedido; verifica actualización de indicadores, cambios de estado, cobro y persistencia después de reiniciar el servicio. Abre dos sesiones y comprueba el rechazo de revisiones desactualizadas.
- Verifica visibilidad de productos, filtros, fotos, enlaces, y que no se filtren registros privados en la vista pública.
- Verifica las credenciales de Cellar y persistencia de imágenes después de redespliegue, si se usa.
- Configura backups de MySQL y Cellar; prueba restauración. Usa HTTPS y controles de acceso del proveedor; añade limitación de intentos de login antes de exponer a tráfico público.

## Alcance y límites
El sistema emplea un único documento JSON versionado en la base de datos, apropiado para un piloto de bajo volumen, no una arquitectura multi-tenant de producción. Las cantidades y métricas usan números JS y no constituyen contabilidad fiscal. Las cifras de cobros del dashboard se atribuyen a la fecha del pedido, no a la fecha real de cada movimiento de caja. No se registran pagos separados, devoluciones ni conciliación bancaria. Los pedidos no admiten múltiples tipos de arreglos ni descuento automático de inventario; no se incluyen compra a proveedores, mermas, gestión de repartidores, turnos, facturación SUNAT, PWA instalable, roles de empleados, notificaciones API ni módulos activables. Estacionalidad referencial por fechas clave, no predicción histórica. Configuraciones adicionales de pagos y entregas se mantienen pendientes. Las fotos de demostración proceden de las referencias del prototipo; sustituirlas por imágenes propias del negocio antes de publicar.

Pruebas realizadas en el entorno de generación: sintaxis Python y JavaScript, validación de estado inicial y separación de datos públicos. La instalación de Django no pudo ejecutarse porque el entorno no tenía acceso al repositorio de dependencias; la prueba en Chromium fue bloqueada por la configuración del navegador. Las pruebas Django incluidas aún deben ejecutarse en un entorno de instalación. MySQL, Cellar y Clever Cloud no han sido verificados en vivo. No usar para operaciones reales hasta completar la lista anterior.


## Novedades V1.0.1
Consulta `ACTUALIZACION_V1.0.1.md` para actualizar sin reinstalar y conocer los límites y pruebas pendientes.
