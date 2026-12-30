# Instalar el kit en Windows con Rakazo y RTX

Esta guía prepara un bot de Rakazo para usar el kit dentro de una computadora
Linux de Docker. Necesitás Windows, una GPU NVIDIA, acceso de administrador y
una instalación de Rakazo compatible con computadoras Docker. **No está
verificada en tu PC**: la prueba final confirma si OptiX funciona allí.

## 1. Preparar Windows y Docker

1. Instalá el controlador NVIDIA actual para tu RTX desde
   [NVIDIA](https://www.nvidia.com/Download/index.aspx). Reiniciá si lo pide.
2. En PowerShell como administrador, instalá o actualizá WSL:

   ```powershell
   wsl --install
   wsl --update
   ```

   Reiniciá si Windows lo solicita y terminá la configuración de la distribución.
3. Instalá [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)
   y activá su motor WSL 2. Abrí Docker Desktop y esperá a que inicie.
4. En PowerShell, probá el acceso a la GPU desde un contenedor:

   ```powershell
   docker run --rm --gpus all ubuntu nvidia-smi
   ```

   Debe aparecer tu GPU. Si falla, resolvé el driver, WSL o Docker antes de
   seguir. Ver [soporte GPU de Docker Desktop](https://docs.docker.com/desktop/features/gpu/).

## 2. Dar acceso a la GPU a Rakazo

En la instalación existente, comprobá primero la versión y el archivo Compose.
El siguiente ajuste aplica al despliegue Docker documentado por Rakazo; no
cambies secretos ni reemplaces su archivo `.env`:

```dotenv
SANDBOX_COMPUTER_COMPUTE_GPUS=all
```

Agregalo o actualizalo en el `.env` de Rakazo, y recreá el supervisor usando
el procedimiento de tu instalación. En el instalador oficial de imágenes,
desde la carpeta de Rakazo dentro de WSL se usa:

```bash
bash install-images.sh
```

El instalador conserva el `.env` existente. Verificá que el Compose de tu
versión pase esta variable al servicio `supervisor` y seguí las instrucciones
de [computadoras Docker](https://github.com/elie222/rakazo/blob/main/docs/self-host-docker-computers.md).
Tras el cambio, la computadora del bot debe aprovisionarse con la nueva
configuración. **No elimines su computadora ni sus datos sin hacer respaldo.**

El acceso se aplica a todas las computadoras de bots de ese supervisor.
Conceder GPU amplía la superficie de riesgo del host: usalo solo con bots y
contenidos de confianza. No hace falta configurar `SANDBOX_COMPUTER_GPU`,
que corresponde al navegador, para solicitar GPU de cómputo.

## 3. Crear el bot e importar la skill

1. En Rakazo, abrí **Settings → Models → OpenAI Codex → Sign in with ChatGPT**.
   Elegí Astra si aparece disponible para tu cuenta. El nombre y la
   disponibilidad dependen de tu proveedor; no se garantiza que esté disponible.
2. Elegí **Create → New bot** y creá un bot para videos 3D. En la configuración
   avanzada seleccioná el modelo conectado y pegá las instrucciones de
   `ai-first/BOT-INSTRUCTIONS.md`.
3. En el menú de cuenta abrí **Skills → From GitHub** e importá:

   `https://github.com/lyonproducer/kit-3D-mobile-skills/tree/main/skills/mobile-3d-kit`

   Revisá la vista previa y confirmá. Esto importa la skill, **no** instala
   Blender ni copia automáticamente todo el kit.
4. Pedile al bot que clone el repositorio en su propia computadora:

   ```bash
   git clone https://github.com/lyonproducer/kit-3D-mobile-skills.git ~/kit-3D-mobile-skills
   ```

   Alternativa sin Git: descomprimí el ZIP y transferí su carpeta completa al
   directorio de trabajo de la computadora del bot mediante los mecanismos de
   archivos de tu instalación. Una carpeta en Windows no aparece automáticamente
   dentro del contenedor.

## 4. Instalar Blender en la computadora del bot

El Blender instalado en Windows no es el ejecutable Linux del contenedor.
Pedile al bot que descargue **Blender para Linux x64** desde
[blender.org/download](https://www.blender.org/download/), descomprima el
archivo oficial con `tar` en su directorio persistente y compruebe su versión.
Usá una versión reciente compatible con la RTX y su driver; no descargues
instaladores de fuentes desconocidas.

Por ejemplo, una vez que el archivo oficial esté en el directorio actual:

```bash
mkdir -p "$HOME/apps"
tar -xf blender-*.tar.xz -C "$HOME/apps"
"$HOME"/apps/blender-*/blender --version
```

Si hay más de un archivo o versión, indicá la ruta exacta en lugar del comodín.
El bot puede usar esa ruta completa para cada comando o agregarla a su `PATH`.
Instalá también FFmpeg y las dependencias que requiera el proyecto; los scripts
de composición existentes pueden necesitar Pillow, NumPy y OpenCV. No incluyas
claves en el repositorio.

## 5. Verificar dentro de la computadora del bot

Pedile al bot ejecutar, ajustando la ruta exacta del binario:

```bash
cd ~/kit-3D-mobile-skills
nvidia-smi
"$HOME"/apps/blender-*/blender -b --python-exit-code 1 -P tests/gpu_smoke.py
```

La salida debe mostrar `GPU_SELECTED` con un dispositivo `OPTIX` y
`GPU_SMOKE_OK`; se crea `output/gpu-smoke.png`. Abrí la imagen y verificá
que no esté vacía. Si `nvidia-smi` funciona pero OptiX falla, revisá driver,
versión de Blender, bibliotecas NVIDIA dentro del contenedor y
[requisitos de Cycles](https://docs.blender.org/manual/en/latest/render/cycles/gpu_rendering.html).
No des por buena una renderización en CPU.

## 6. Crear el primer video

Entregale al bot el brief, capturas, tipografías y archivos que estés autorizado
a usar. Pedile una prueba corta a baja resolución y comprobá el resultado antes
del render final. El kit no incluye los proyectos, capturas, fuentes ni audios
externos de Dolarify; algunos módulos apuntan a esas rutas originales y necesitan
que se proporcionen o adapten.

Ejemplo:

> Usá la skill mobile-3d-kit para crear un reel vertical de mi app con las
> capturas adjuntas. Primero verificá OptiX y mostrame un preview corto; no
> publiques ni gastes créditos sin mi aprobación.
