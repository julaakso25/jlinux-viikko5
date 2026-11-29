# JLinux · Viikko 5

Flask + Gunicorn -chat, paikallinen Ollama-malli ja MariaDB:hen tallentuva, selainistuntokohtainen keskusteluhistoria. Sovellus toimii Nginxin takana polussa `/viikko5/`.

**Asennus ja palautus vaihe vaiheelta: [OHJEET_ALUSTA_LOPPUUN.md](OHJEET_ALUSTA_LOPPUUN.md).**

## Käynnissä oleva toteutus

Kun käyttöönotto-ohje on suoritettu, A-palvelimelta löytyvät:

- chat: `http://A-PALVELIMEN-JULKINEN-IP/viikko5/`
- dokumentaatio ja todelliset testitulokset: `/viikko5/docs/`
- käynnissä olevan version Git SHA ja riippuvuuksien tila: `/viikko5/health`

Palvelimen tarkka osoite määritetään GitHub Actionsin `SERVER_HOST`-salaisuudessa. Dokumentaatiosivu linkittää repositorioon ja Actions-ajoihin. Repositoriossa olevat testitulokset ovat aluksi täyttämätön pohja; ne täydennetään vasta palvelimella tehtyjen testien perusteella.

## Rakenne

| Kohde | Tehtävä |
| --- | --- |
| `app/` | Flask, käyttöliittymä, MariaDB ja paikallisen mallin rajapinta |
| `tests/` | Testit ilman oikeaa tietokantaa tai kielimallia |
| `.github/workflows/ci-deploy.yml` | Lint ja testit kaikille push- ja pull request -tapahtumille; mainin julkaisu testien jälkeen |
| `scripts/bootstrap.sh` | Kertaluonteinen käyttäjien, tietokannan ja asetusten valmistelu A:lla |
| `scripts/add_nginx_include.py` | Yhden includen lisääminen nykyiseen Nginx-sivustoon; asetuksen testaus ja palautus virheessä |
| `scripts/deploy.sh` | Version siirron jälkeinen asennus, palvelun päivitys, health-testaus ja palvelinpuolen palautusyritys virheessä |
| `scripts/collect-evidence.sh` | Palvelimen todistetulosteet ilman salasanoja |
| `config/` | Nginx-snippet, systemd-palvelu ja Ollaman paikallinen kuuntelu |
| `schema.sql` | Sovelluksen tietokanta ja viestitaulu |
| `docs/test-results.json` | Todelliset havainnot ja GitHub-ajojen linkit; näytetään dokumentaatiosivulla |

## Testit

Python 3.10 tai uudempi:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/pytest -q
```

GitHub Actions tekee samat tarkistukset Python 3.10:llä. Testit käyttävät tietokannan ja mallin testituplia. Tuotantotunnuksia tai mallin latausta ei tarvita testien ajamiseen.

## Käyttöönoton periaatteet

Valmistele A kerran ohjeen mukaan, lisää erillinen CI:n SSH-avain ja neljä Actions-salaisuutta. Sen jälkeen `git push origin main` testaa ja julkaisee version automaattisesti. Julkaisu ei käytä manuaalista hyväksyntää. PR:t ja muiden haarojen pushit testataan mutta niitä ei julkaista.

Sovellus käyttää ei-kirjautuvaa `jlweek5`-Linux-käyttäjää ja saman nimistä tietokantatunnusta, jolla on vain SELECT- ja INSERT-oikeudet omaan tietokantaan. Salaisuudet ovat palvelimen `/etc/jlinux-week5/app.env`-tiedostossa (root:jlweek5, 0640). Julkaisun SSH-tunnus on `ubuntu`: sen erillinen CI-avain on sudo-oikeuksien vuoksi ylläpito-oikeuksinen. Sitä ei tallenneta tähän repositorioon.

Nginx välittää `/viikko5/`-polun localhostiin. Nykyiset sivustot säilytetään. Ollama kuuntelee vain `127.0.0.1:11434` ja sovellus oletuksena `127.0.0.1:18505`. Todennettavat testit, resurssit, SSH-ratkaisu ja replikaation rajaus dokumentoidaan sivulla `/viikko5/docs/`.


Pull requests are tested before deployment.
