# Política de firma de código / Code signing policy

> Estado: **propuesta** para solicitar firma gratuita a [SignPath Foundation](https://signpath.org).
> Status: **draft** for the SignPath Foundation open-source program.

Cuando se apruebe, los archivos de Windows de cada versión se firmarán así:
*Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).*

## Qué se firma / What gets signed
- `GameDeckSetup.exe` (instalador) y `GameDeck.exe` de cada versión publicada en
  [Releases](https://github.com/ClaudioCodea/GameDeck/releases).
- Solo lo que compila GitHub Actions desde este repositorio público con `.github/workflows/build.yml`.
  Nunca se firman archivos compilados en una PC personal.
- No se firman como propias las herramientas de terceros incluidas (PresentMon, LibreHardwareMonitor): conservan
  la firma y la licencia de sus autores (ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

## Personas y permisos / Team roles
| Rol | Quién | Puede |
|---|---|---|
| Autor y aprobador | [@ClaudioCodea](https://github.com/ClaudioCodea) | Aprobar cambios, publicar versiones y aprobar cada firma |
| Colaboradores | cualquiera | Proponer cambios con *pull requests*, que el aprobador revisa |

- Todas las cuentas con permisos usan autenticación de dos factores (GitHub y SignPath).
- Cada firma de una versión se aprueba a mano.

## Privacidad / Privacy
GameDeck no manda datos personales a ningún servidor. Ver el [aviso de privacidad](https://claudiocodea.github.io/GameDeck/privacidad.html).
