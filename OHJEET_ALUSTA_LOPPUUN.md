# Viikko 5: alusta valmiiseen palautukseen

Tämä ohje ja mukana oleva koodi kattavat tehtävänannon kaikki seitsemän arviointikohtaa (yhteensä 8 pistettä). Tee vaiheet järjestyksessä. **Pelkkä koodipaketin lataaminen ei vielä ole valmis palautus:** lopuksi tarvitset toimivan julkisen chatin, onnistuneet ja epäonnistuneen Actions-ajon sekä itse mitatut testitulokset.

Ohje on sovitettu aiempaan JLinux-pakettiisi. Sen mukaan A:n osoite oli **193.166.24.87**, B:n **193.166.24.105**, GitHub-tunnus **julaakso25** ja henkilökohtainen SSH-avain **`~/.ssh/linuxkurssi-jlinux`**. Tarkista nykyiset IP-osoitteet cPoudasta ennen aloittamista. Jos osoite on vaihtunut, käytä uutta osoitetta kaikissa tämän ohjeen kohdissa.

**Komennon paikka on merkitty jokaisen vaiheen kohdalle:**

- **PowerShell:** Windows-koneesi komentorivi.
- **A-palvelin:** PowerShellistä avattu SSH-yhteys JLinuxiin; rivin alussa näkyy esimerkiksi `ubuntu@jlinux`.
- **Selain:** GitHub, cPouta tai oma verkkosivusi.

Jos komento antaa virheen, korjaa se ennen seuraavaa vaihetta. Älä aja Linux-komentoja suoraan Windowsin PowerShellissä.

## 1. Pura koodipaketti Windowsissa

Lataa `jlinux-viikko5.zip` Lataukset-kansioon. Pura ZIP oikeaksi kansioksi; älä avaa projektia suoraan ZIP-tiedoston sisältä.

**PowerShell:**

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\OAMK" | Out-Null
Expand-Archive -Path "$env:USERPROFILE\Downloads\jlinux-viikko5.zip" -DestinationPath "$env:USERPROFILE\OAMK"
$Project = Join-Path $env:USERPROFILE 'OAMK\jlinux-viikko5'
Set-Location $Project
code .
```

Jos latasit ZIPin muualle, muuta ensimmäisen `Expand-Archive`-komennon polku. Jos kohdekansiossa on jo oma työsi, älä pura sen päälle. Paketin juuressa pitää näkyä `app`, `tests`, `scripts`, `config`, `.github` ja `README.md`.

Määritä saman PowerShell-ikkunan muuttujat:

```powershell
$ServerA = '193.166.24.87'
$ServerB = '193.166.24.105'
$Key = Join-Path $env:USERPROFILE '.ssh\linuxkurssi-jlinux'
$CiKey = Join-Path $env:USERPROFILE '.ssh\jlinux-week5-actions'
$Project = Join-Path $env:USERPROFILE 'OAMK\jlinux-viikko5'
Test-Path $Key
```

Viimeisen komennon pitää tulostaa `True`. Muussa tapauksessa käytä sitä yksityisen avaimen polkua, jolla nykyinen JLinux-yhteytesi toimii. `$Key` on vanha henkilökohtainen avaimesi; `$CiKey` luodaan myöhemmin erikseen.

Jos avaat myöhemmin uuden PowerShell-ikkunan, suorita tämä muuttujalohko uudelleen.

## 2. Tarkista A, portit, muisti ja levy

**PowerShell:**

```powershell
ssh -i $Key "ubuntu@$ServerA"
```

**A-palvelin:**

```bash
hostname
free -h
df -h /
sudo ss -ltnp
systemctl list-units --type=service --state=running --no-pager
sudo mariadb -NBe 'SELECT @@global.read_only;'
sudo nginx -t
```

Tarkista tuloksista:

1. Olet A:lla. `read_only`-arvon pitää olla **0**. Jos se on 1, älä poista lukutilaa vaan yhdistä oikealle A-palvelimelle.
2. Nginx ja MariaDB ovat käytössä ja `nginx -t` onnistuu.
3. Portti **18505** on vapaa. Sitä käytetään vain localhostissa. Jos portti on käytössä, valitse muu vapaa portti, esimerkiksi 18506, ja käytä sitä alustuksessa sekä myöhemmässä ulkoisessa porttitestissä.
4. Tarkista myös **11434**. Jos sitä käyttää jo Ollama, voit hyödyntää nykyistä asennusta. Jos sitä käyttää jokin muu palvelu, älä pysäytä kyseistä palvelua tai asenna Ollamaa sen päälle; porttiristiriita on ratkaistava ennen tätä oletusasetuksin tehtävää asennusta.
5. Pienelle `qwen2.5:0.5b`-mallille käytännöllinen lähtökohta on vähintään 2 GiB RAMia ja noin 1 GiB käytettävissä olevaa muistia ennen mallin lataamista. Tämä ei ole muistinkäytön takuu: mittaa käyttö mallin ollessa ladattu. Varaa levylle vähintään noin 6 GiB vapaata tilaa asennusta ja julkaisuversioita varten; mahdollinen swap tarvitsee lisää levytilaa.

Jos resurssit ovat liian pienet, suurenna A:n instanssia cPoudassa ennen jatkamista. Ota ensin snapshot. cPoudan instanssin toimintovalikosta tehtävä resize vaatii sopivan vapaan kiintiön; valitse riittävästi muistia sisältävä flavor, vahvista onnistunut resize ja varmista käynnistymisen jälkeen vanhojen sivujen toiminta. Jos levy jää pieneksi, suurempi RAM-flavor ei välttämättä kasvata levyä: tarkista `df -h /` erikseen.

Jos RAMia on vähintään 2 GiB mutta swap puuttuu ja levytilaa on riittävästi, voit lisätä 2 GiB swapia **A:lla** näin. Älä aja tätä, jos samanniminen tiedosto on jo olemassa:

```bash
swapon --show
sudo bash -euo pipefail <<'EOF'
if [ -e /swapfile-week5 ]; then
    echo 'Tiedosto on jo olemassa. Mitään ei muutettu.' >&2
    exit 1
fi
fallocate -l 2G /swapfile-week5
chmod 600 /swapfile-week5
mkswap /swapfile-week5
swapon /swapfile-week5
grep -q '^/swapfile-week5[[:space:]]' /etc/fstab || printf '/swapfile-week5 none swap sw 0 0\n' >> /etc/fstab
EOF
free -h
```

Swap voi auttaa muistipiikeissä mutta hidastaa mallia; se ei korvaa riittävää RAMia. Kirjaa mahdollinen resize tai swap myöhemmin dokumentaatioon.

Tarkista selaimessa myös vanhat osoitteet ennen muutoksia:

- A: `http://193.166.24.87/viikko2/`
- A: `http://193.166.24.87/viikko3/`
- B: `http://193.166.24.105/viikko4/`

Palaa PowerShelliin komennolla `exit`.

## 3. Luo uusi julkinen GitHub-repositorio

**Selain, GitHub:** luo käyttäjälle `julaakso25` uusi repositorio nimeltä **`jlinux-viikko5`**.

- Valitse **Public**.
- Älä lisää GitHubin kautta README:tä, .gitignorea tai lisenssitiedostoa, koska paketti sisältää jo tarvittavat tiedostot.
- Uusi repo pidetään erillään aiempien viikkojen repositoriosta.

**PowerShell:**

```powershell
Set-Location $Project
git init -b main
git add .
git commit -m "Build local chat, database storage and automated deployment"
git remote add origin https://github.com/julaakso25/jlinux-viikko5.git
```

Älä pushaa vielä. Valmistele palvelin ja Actions-salaisuudet ensin.

Jos Git pyytää nimeä ja sähköpostia, aseta ne tässä repossa ja aja commit uudelleen:

```powershell
git config user.name "Justus Laaksonen"
git config user.email (Read-Host "GitHub-sähköposti tai GitHubin Settings > Emails -sivun noreply-osoite")
git commit -m "Build local chat, database storage and automated deployment"
```

## 4. Siirrä alustustiedostot A:lle

**PowerShell:**

```powershell
Set-Location $Project
$InitialArchive = Join-Path $env:TEMP 'jlinux-week5-initial.tgz'
git archive --format=tar.gz -o "$InitialArchive" HEAD
scp -i $Key "$InitialArchive" "ubuntu@${ServerA}:/home/ubuntu/jlinux-week5-initial.tgz"
ssh -i $Key "ubuntu@$ServerA"
```

**A-palvelin:**

```bash
mkdir -p ~/jlinux-week5-setup
tar -xzf ~/jlinux-week5-initial.tgz -C ~/jlinux-week5-setup
cd ~/jlinux-week5-setup
sudo bash scripts/bootstrap.sh 18505 https://github.com/julaakso25/jlinux-viikko5
```

Jos valitsit muun vapaan sovellusportin, korvaa `18505` sillä. Skripti varmistaa portin vapauden ja tietokannan kirjoitettavuuden, asentaa Pythonin työkalut ja luo:

- ei-kirjautuvan Linux-käyttäjän `jlweek5`;
- `jlweek5`-tietokannan, viestitaulun ja tietokantatunnuksen, jolla on vain SELECT ja INSERT;
- palvelimella generoidut salaisuudet tiedostoon `/etc/jlinux-week5/app.env`;
- vain viikon 5 Nginx-snippetin.

Tietokantayhteys käyttää palvelimelta selvitettyä Unix-socketia. Näin MariaDB:n `jlweek5@localhost`-tunnus vastaa käytettyä paikallista yhteyttä.

Salaisuuksia ei tulosteta. Älä kopioi ympäristötiedostoa GitHubiin. Jos alustus ilmoittaa jo olemassa olevasta asennuksesta, älä poista asetuksia tai vaihda salasanoja summittaisesti.

## 5. Lisää uusi polku nykyiseen Nginxiin

**A-palvelin, edelleen `~/jlinux-week5-setup`:**

```bash
ls -l /etc/nginx/sites-enabled/
sudo python3 scripts/add_nginx_include.py /etc/nginx/sites-available/default
sudo nginx -t
```

Tavallisessa aiemmassa Ubuntu-asennuksessa sivusto on `default`. Jos aktiivinen sivustosi on eri tiedostossa, anna skriptille sen oikea polku. Skripti hyväksyy vain sites-enabled-hakemistosta käytössä olevan sivuston.

Skripti lisää olemassa olevan `server { ... }`-lohkon sisään vain tämän rivin:

```nginx
include /etc/nginx/snippets/jlinux-week5.conf;
```

Se säilyttää vanhat location-lohkot, tekee asetustiedostosta varmuuskopion, testaa Nginxin ja lataa asetuksen uudelleen. Jos tiedostossa on useita aktiivisia server-lohkoja, skripti pysähtyy: tarkista tiedostosta, mikä lohko palvelee nykyisiä HTTP-sivujasi, ja käytä sen numeroa, esimerkiksi:

```bash
sudo less /etc/nginx/sites-available/default
sudo python3 scripts/add_nginx_include.py /etc/nginx/sites-available/default --server-index 1
```

`--server-index` on aktiivisten server-lohkojen järjestysnumero, ei rivinumero. Älä korvaa koko sivuston asetusta paketin snippetillä. `/viikko5/` voi vielä antaa 502-virheen: sovellus käynnistyy vasta ensimmäisessä automaattisessa julkaisussa.

## 6. Asenna ja kokeile paikallista mallia

**A-palvelin:** jos Ollama ei ole vielä asennettu:

```bash
curl -fsSL https://ollama.com/install.sh -o /tmp/jlinux-ollama-install.sh
sh /tmp/jlinux-ollama-install.sh
```

CPU-palvelimella ilmoitus GPU:n puuttumisesta on tavallinen. Tee sitten paikallinen kuunteluasetus:

```bash
cd ~/jlinux-week5-setup
sudo install -d -m 755 /etc/systemd/system/ollama.service.d
sudo install -m 644 config/ollama-local.conf /etc/systemd/system/ollama.service.d/week5-local.conf
sudo systemctl daemon-reload
sudo systemctl enable --now ollama
sudo systemctl restart ollama
ollama pull qwen2.5:0.5b
ollama run qwen2.5:0.5b "Say hello in one short sentence."
ollama list
ollama ps
free -h
df -h /
sudo ss -ltnp
```

Mallin on vastattava. `ollama ps` näyttää, että malli on ladattu; tee muistimittaus heti sen jälkeen. Kuunteluosoitteen pitää olla **127.0.0.1:11434**, ei `0.0.0.0:11434` eikä julkinen IP. Sovellus käyttää tätä paikallista mallia ilman OpenAI-avainta tai muuta ulkoista mallipalvelua.

Älä jatka ensimmäiseen julkaisuun ennen kuin malli toimii. Jos lataus katkeaa, saman `ollama pull` -komennon voi uusia. Jos muistia ei riitä, palaa resurssikohtaan.

## 7. Tarkista SSH:n avainkirjautuminen

GitHubin runnerien IP-osoitteet vaihtuvat. Tässä toteutuksessa käytetään GitHubin ylläpitämiä runnereita ja avataan A:n SSH niille. Varmista ensin, että SSH käyttää avaimia.

**A-palvelin:**

```bash
sudo sshd -T | grep -E '^(passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication) '
```

Odotus: `passwordauthentication no`, `kbdinteractiveauthentication no`, `pubkeyauthentication yes`.

Jos salasanakirjautuminen on sallittu, pidä nykyinen SSH-istunto auki ja tee avainkirjautumisen asetus:

```bash
sudo tee /etc/ssh/sshd_config.d/00-week5-keys-only.conf >/dev/null <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
EOF
sudo sshd -t
sudo systemctl reload ssh
sudo sshd -T | grep -E '^(passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication) '
```

Varmista toisesta PowerShell-ikkunasta, että oma avaimesi toimii edelleen. Sulje vanha istunto vasta tämän jälkeen. `sshd -T` näyttää yleisasetukset; jos olet itse tehnyt käyttäjä- tai osoitekohtaisia Match-sääntöjä, tarkista myös niiden vaikutus ennen SSH:n avaamista.

Palaa pääasiallisessa ikkunassa PowerShelliin komennolla `exit`.

## 8. Luo GitHub Actionsille oma SSH-avain

**PowerShell:**

```powershell
ssh-keygen -t ed25519 -C "jlinux-week5-github-actions" -f $CiKey
```

Kun kysytään passphrasea, paina Enter ja uudelleen Enter. Tämä uusi avain on automaattista ajoa varten. Jos samanniminen avain on jo olemassa, älä korvaa sitä vahingossa.

Lisää **vain uuden avaimen julkinen osa** A:n ubuntu-käyttäjälle:

```powershell
$PublicKey = (Get-Content "$CiKey.pub" -Raw).Trim()
"restrict $PublicKey" | ssh -i $Key "ubuntu@$ServerA" 'umask 077; mkdir -p ~/.ssh; cat >> ~/.ssh/authorized_keys'
ssh -i $CiKey -o IdentitiesOnly=yes "ubuntu@$ServerA" "sudo -n true"
```

Viimeinen komento onnistuu ilman salasanakyselyä eikä tulosta mitään. `restrict` estää avaimelta esimerkiksi porttiohjaukset ja interaktiivisen terminaalin. Etäkomennot ja tiedostonsiirto toimivat.

Tässä käytetään nykyistä `ubuntu`-ylläpitotunnusta, jotta julkaisu voi asentaa Nginx- ja systemd-asetukset. **CI-avain on sen vuoksi ylläpito-oikeuksinen.** Säilytä se vain omassa `.ssh`-kansiossa ja GitHubin Secretsissä. Sovellus itse käyttää eri, rajattua `jlweek5`-tunnusta.

## 9. Lisää neljä GitHub Actions -salaisuutta

**Selain, uusi repositorio:** `Settings → Secrets and variables → Actions → New repository secret`.

| Nimi täsmälleen näin | Sisältö |
| --- | --- |
| `SERVER_HOST` | A:n nykyinen julkinen IP, esimerkiksi `193.166.24.87`. Ei `http://`-alkua tai polkua. |
| `SERVER_USER` | `ubuntu` |
| `SSH_PRIVATE_KEY` | Uuden `jlinux-week5-actions`-avaimen yksityinen sisältö kokonaan |
| `SSH_KNOWN_HOSTS` | A:n julkisen SSH-isäntäavaimen sisältävä known_hosts-rivi |

Kopioi uusi yksityinen CI-avain leikepöydälle **PowerShellissä**:

```powershell
Get-Content $CiKey -Raw | Set-Clipboard
```

Liitä se **ainoastaan `SSH_PRIVATE_KEY`-salaisuuden kenttään**. Älä liitä sitä keskusteluun, README:hen tai mihinkään repositorion tiedostoon. Älä käytä `$Key`-muuttujan osoittamaa henkilökohtaista avainta.

Hae isäntäavain jo luotetun henkilökohtaisen SSH-yhteytesi kautta:

```powershell
$HostPublicKey = (ssh -i $Key "ubuntu@$ServerA" "cat /etc/ssh/ssh_host_ed25519_key.pub").Trim()
$KnownHostsLine = "$ServerA $HostPublicKey"
$KnownHostsLine | Set-Clipboard
```

Liitä rivi `SSH_KNOWN_HOSTS`-salaisuuteen. Näin workflow tarkistaa palvelimen identiteetin valmiiksi luotetulla avaimella eikä hyväksy verkosta sattumanvaraista avainta. Jos SSH ilmoittaa muuttuneesta isäntäavaimesta, selvitä muutos cPoudan konsolista; älä ohita tarkistusta.

Tietokantasalasanaa ei tarvita GitHubiin: se on jo palvelimen suojatussa ympäristötiedostossa.

## 10. Salli runnerin SSH-yhteys A:lle

**Selain, cPouta:**

1. Avaa `Network → Security Groups`.
2. Luo erillinen ryhmä, esimerkiksi `jlinux-week5-ci`.
3. Lisää siihen ingress-sääntö: **SSH / TCP / portti 22 / IPv4 CIDR `0.0.0.0/0`**.
4. Liitä uusi ryhmä **vain A/JLinux-instanssiin** instanssin security group -valinnasta. Säilytä A:n aiemmat ryhmät ja niiden säännöt.
5. Älä poista Egress-sääntöjä. Ne tarvitaan muun muassa pakettien ja mallin lataamiseen.
6. Älä avaa portteja 11434 tai 18505 internetiin. Nykyinen HTTP/80-sääntö säilytetään.

Jos A:lla on lisäksi aktiivinen paikallinen palomuuri, myös sen on sallittava TCP/22 ja HTTP/80. Tarkista tila `sudo ufw status`; älä poista muita nykyisiä sääntöjä.

Kirjaa dokumentaatioon tämän ratkaisun seuraus: SSH-porttiin voi yrittää yhteyttä mistä tahansa, koska runnerien lähdeosoitteet vaihtuvat. Salasanakirjautuminen on estetty, käytössä on erillinen avain, avain on GitHub Secretsissä ja isäntäavain tarkistetaan. Avaimen vuoto antaisi ubuntu-tunnuksen ylläpito-oikeudet. Rajattu lähdeverkko tai oma runner olisi tiukemmin rajattu vaihtoehto, mutta niitä ei käytetä tässä ohjeessa.

## 11. Käynnistä ensimmäinen automaattinen julkaisu

**PowerShell:**

```powershell
Set-Location $Project
git status
git push -u origin main
```

Hyväksy tarvittaessa Gitin normaali kirjautuminen omaan GitHub-tiliisi.

**Selain, GitHub → Actions:** avaa `Test and deploy Week 5`.

- `test`-työssä lintin ja kaikkien testien pitää onnistua.
- Tämän jälkeen `deploy`-työn pitää onnistua.
- Julkaisulokissa näkyy koodin siirto, riippuvuuksien asennus, `HEALTH OK` ja `DEPLOY OK`.
- Viimeinen vaihe tarkistaa julkisen `/viikko5/health`-osoitteen ja täyden commit-SHA:n.

Odota tämän ajon valmistumista ennen seuraavaa pushia. Tallenna ajon URL ja commit-SHA muistiin **ensimmäiseksi onnistuneeksi julkaisuksi**.

**PowerShell:**

```powershell
$GoodSha = (git rev-parse HEAD).Trim()
$Health = Invoke-RestMethod "http://$ServerA/viikko5/health"
$Health
$Health.commit -eq $GoodSha
```

Odotus: `status` on `ok` ja vertailu tulostaa `True`.

## 12. Testaa chat, historia, istunnot ja julkiset portit

**Selain:** avaa `http://193.166.24.87/viikko5/` (käytä nykyistä A:n osoitetta).

1. Lähetä lyhyt viesti, esimerkiksi “Sano hei yhdellä lauseella.” Vastaus voi kestää ensimmäisellä kerralla. Kirjaa viesti, saatu vastaus ja testiaika.
2. Paina F5. Molempien viestien pitää säilyä.
3. Sulje kaikki aiemmat yksityiset/incognito-ikkunat ja avaa uusi yksityinen ikkuna. Avaa sama chat. Sen pitää olla tyhjä. Lähetä siellä eri viesti ja varmista, etteivät keskustelut sekoitu. Pelkkä uusi tavallinen välilehti ei ole uusi istunto.
4. Tarkista, että sivu on tyylitelty. F12 → Network: CSS, JavaScript ja `/viikko5/api/`-pyynnöt eivät saa antaa 404-virheitä.
5. Avaa Dokumentaatio-linkki. Sivulla saa tässä vaiheessa vielä olla keskeneräisiä testituloksia.

**PowerShell:**

```powershell
Test-NetConnection -ComputerName $ServerA -Port 80
Test-NetConnection -ComputerName $ServerA -Port 11434
Test-NetConnection -ComputerName $ServerA -Port 18505
```

Odotus: portissa 80 `TcpTestSucceeded` on **True**; porteissa 11434 ja 18505 se on **False**. Käytä valitsemaasi sovellusporttia, jos vaihdoit sen. Testaa lisäksi selaimessa `http://A:N-IP:11434/` ja `http://A:N-IP:18505/`: niiden pitää kieltäytyä yhteydestä tai aikakatkaista.

Yhdistä ensin A:lle **PowerShellissä**:

```powershell
ssh -i $Key "ubuntu@$ServerA"
```

**A-palvelin:** vahvista, että keskusteluja on oikeasti MariaDB:ssä:

```bash
sudo mariadb -e "SELECT COUNT(*) AS messages, COUNT(DISTINCT conversation_id) AS conversations FROM jlweek5.messages;"
sudo ss -ltnp
```

Jos lähetit yhden viestin kahdesta eri istunnosta, rivejä on vähintään 4 ja keskusteluja vähintään 2. Kirjaa todellinen tulos. Paikallinen porttitarkistus vahvistaa, että palvelut kuuntelevat 127.0.0.1:ssä; ulkoinen timeout yksin ei todista tätä.

Palaa PowerShelliin komennolla `exit` ennen seuraavaa vaihetta.

## 13. Todista, että epäonnistunut testi estää julkaisun

Tämä vaihe tehdään tarkoituksella. Nykyisen toimivan palvelun pitää pysyä käynnissä.

**PowerShell:**

```powershell
Set-Location $Project
$GoodSha = (git rev-parse HEAD).Trim()
@'
def test_ci_gate_demonstration(client):
    assert client.get("/viikko5/health").status_code == 503
'@ | Set-Content -Encoding UTF8 tests/test_ci_gate_demo.py
git add tests/test_ci_gate_demo.py
git commit -m "Demonstrate that a failing health test blocks deployment"
git push
```

Testi odottaa tahallaan väärää tulosta: testisovelluksen terve health palauttaa 200, ei 503.

**GitHub → Actions:** odota ajon valmistumista. Lintin pitää onnistua, pytest-vaiheen epäonnistua ja `deploy`-työn näkyä **skipped**. Kopioi tämän punaisen ajon URL dokumentaatiota varten.

**PowerShell:**

```powershell
(Invoke-RestMethod "http://$ServerA/viikko5/health").commit -eq $GoodSha
```

Tuloksen pitää edelleen olla **True**: rikkoutuva commit ei päätynyt palvelimelle. Mainin uusin commit ja health ovat tässä vaiheessa tarkoituksella erilaiset.

Korjaa tilanne seuraavaksi, tekemättä välissä muita committeja:

```powershell
git revert HEAD --no-edit
git push
```

Odota uutta vihreää `test` + `deploy` -ajoa. Tallenna sen URL ja SHA **toiseksi onnistuneeksi julkaisuksi**. Se on eri commit kuin ensimmäinen onnistunut julkaisu.

```powershell
$GoodSha = (git rev-parse HEAD).Trim()
(Invoke-RestMethod "http://$ServerA/viikko5/health").commit -eq $GoodSha
```

Tuloksen pitää olla taas True. Älä poista punaista ajoa tai kirjoita commit-historiaa uudelleen: arvioijan pitää nähdä, että putki esti julkaisun.

## 14. Tarkista myös pull request -ajo

**PowerShell:**

```powershell
git switch -c verify-pr-pipeline
Add-Content -Encoding UTF8 README.md "`nPull requests are tested before deployment."
git add README.md
git commit -m "Clarify that pull requests are tested before deployment"
git push -u origin verify-pr-pipeline
```

**GitHub:** tee tästä haarasta pull request mainiin. Odota, että PR:n lint ja testit menevät läpi. PR-ajon `deploy` on skipped. Tallenna PR:n Actions-ajon linkki.

Yhdistä PR mainiin GitHubin **Merge pull request** -toiminnolla. Mainin push käynnistää taas automaattisen julkaisun; odota sen vihreää tulosta.

**PowerShell:**

```powershell
git switch main
git pull --ff-only
```

## 15. Testaa uudelleenkäynnistys ja aikaisemmat työt

Pidä tavallinen chat-sivu auki selaimessa. Yhdistä A:lle **PowerShellissä**:

```powershell
ssh -i $Key "ubuntu@$ServerA"
```

**A-palvelin:**

```bash
cat /proc/sys/kernel/random/boot_id
systemctl is-enabled jlinux-week5.service ollama.service
sudo reboot
```

Tallenna ensimmäinen boot-ID. Molempien palveluiden pitää olla enabled. SSH katkeaa rebootissa normaalisti. Odota koneen käynnistymistä ja yhdistä uudelleen:

**PowerShell:**

```powershell
ssh -i $Key "ubuntu@$ServerA"
```

**A-palvelin:**

```bash
cat /proc/sys/kernel/random/boot_id
systemctl is-active jlinux-week5.service ollama.service nginx.service mariadb.service
curl -fsS http://127.0.0.1/viikko5/health
```

Uuden boot-ID:n pitää olla eri. Palveluiden pitää olla active ilman käsin tehtyä start-komentoa.

**Selain:** päivitä chat. Vanhan keskustelun pitää säilyä, ja uuden viestin pitää saada vastaus. Avaa myös A:n `/viikko2/`, A:n `/viikko3/` ja B:n `/viikko4/`. Kirjaa tulokset ja testiaika. B:n laskurin tulee edelleen päivittyä A:n laskuria käyttämällä.

Kirjoita A:n komentoriville `exit` palataksesi PowerShelliin.

## 16. Vahvista viikon 4 replikaation rajaus

Aiemmassa paketissasi B kopioi vain taulua `jlweek2.counter`. Tämä uusi chat käyttää erillistä `jlweek5`-tietokantaa. Tarkista nykyinen asetus ennen kuin kirjoitat asiasta dokumentaatioon.

**PowerShell, A:n SSH-istunnosta poistumisen jälkeen:**

```powershell
ssh -i $Key "ubuntu@$ServerB"
```

**B-palvelin, vain lukevat tarkistukset:**

```bash
sudo mariadb -e 'SHOW SLAVE STATUS\G' | grep -E 'Replicate_Do_Table:|Slave_IO_Running:|Slave_SQL_Running:'
sudo mariadb -e "SHOW DATABASES LIKE 'jlweek5';"
```

Odotus aiemman asennuksen perusteella: suodatin `jlweek2.counter`, molemmat säikeet Yes, chat-tietokantaa ei näy B:llä. Kirjaa **todellinen** tulos. Älä muuta replikaatioasetuksia tämän tehtävän vuoksi. Jos suodatin on ennallaan, perustelu on: chat-tietokantaa ei replikoida, koska viikon 4 replikaatio on rajattu vanhaan laskuritauluun. Chat-palvelun vaatima kirjoitus tehdään A:lla.

Palaa PowerShelliin komennolla `exit`.

## 17. Kerää vaaditut palvelintodisteet

**PowerShell:** yhdistä takaisin A:lle.

```powershell
ssh -i $Key "ubuntu@$ServerA"
```

**A-palvelin:**

```bash
ollama run qwen2.5:0.5b "Reply with one word: hello."
sudo bash /opt/jlinux-week5/current/scripts/collect-evidence.sh
```

Tee keräys heti mallin vastauksen jälkeen, jotta muisti mitataan mallin ollessa ladattu. Skripti tallentaa dokumentaatiosivua varten:

- `systemctl status`, User, Group ja palveluiden automaattisen käynnistyksen;
- sovellushakemiston ja ympäristötiedoston oikeudet;
- `SHOW GRANTS` -tuloksen ilman tunnistautumistiivistettä;
- `ollama list`, `ollama ps`, `free -h` ja `df -h`;
- `ss -ltnp`-tulosteen;
- boot-ID:n ja käynnissä olevan commit-SHA:n.

**Selain:** avaa `/viikko5/docs/` ja varmista, että tulosteet näkyvät. Niissä ei saa olla salasanoja tai yksityisiä avaimia. Ympäristötiedostosta näytetään vain oikeudet, ei sisältöä.

Kirjoita A:n komentoriville `exit` ennen Windowsissa tehtäviä seuraavia vaiheita.

## 18. Täydennä dokumentaatio oikeilla tuloksilla

**Windowsin VS Code:** avaa `docs/test-results.json`.

Täydennä ensin yleiset kentät:

| Kenttä | Mitä kirjoitat |
| --- | --- |
| `tested_at` | Todellinen testauspäivä ja kellonaika aikavyöhykkeineen |
| `resources` | RAM, vapaa/käytettävissä oleva muisti mallin ollessa ladattu, levytila, mahdollinen swap/resize |
| `ssh_policy` | Toteutunut SSH-avaus, avainkirjautuminen, erillinen CI-avain ja sen ylläpito-oikeuksien vaikutus |
| `replication` | B:ltä tarkistettu suodatin ja replikoituuko chat-tietokanta; perustelu |
| `lesson` | Yksi itse havaittu ongelma ja ratkaisu tai oikeasti opittu asia |

Täytä jokaisesta `checks`-kohdasta:

- `status`: kirjoita **`hyväksytty` vain, kun testi onnistui**. Muuten kirjaa havaittu ongelma ja korjaa se.
- `details`: kerro mitä teit ja mitä näit; lisää tarpeen mukaan SHA:t, boot-ID:t, porttitestin tulokset ja kellonaika.
- `url`: `deploy1`, `blocked`, `deploy2` ja `pull_request` tarvitsevat oikean GitHub Actions -ajon URL:n. Muissa kohdissa URL voi olla tyhjä.

JSONissa tekstit ovat lainausmerkkien sisällä. Jos käytät tekstissä lainausmerkkiä, kirjoita se `\"`-muodossa. Älä poista pilkkuja tai aaltosulkeita. Muuta havaintotekstit omiksi todellisiksi tuloksiksesi: mallipohja ei ole näyttö testin suorittamisesta.

**PowerShell:** tarkista JSON ja keskeneräiset kohdat:

```powershell
Set-Location $Project
Get-Content docs/test-results.json -Raw -Encoding UTF8 | ConvertFrom-Json | Out-Null
Select-String -Path docs/test-results.json -Encoding UTF8 -Pattern 'Täydennä|Kirjoita yksi|tekemättä'
git diff --check
```

JSON-tarkistus ei saa antaa virhettä. Select-String ei saa enää löytää keskeneräisiä täydennystekstejä. Tallenna sitten dokumentaatio:

```powershell
git add docs/test-results.json
git commit -m "Document deployment runs, isolation, permissions and reboot verification"
git push
```

Odota taas vihreä `test` + `deploy`. Dokumentaatio julkaistaan samalla automaattisella putkella. Palvelimen erikseen kerätyt todisteet säilyvät uuden julkaisun yli.

## 19. Viimeinen tarkistus ja palautus

**PowerShell:**

```powershell
$FinalSha = (git rev-parse HEAD).Trim()
$FinalHealth = Invoke-RestMethod "http://$ServerA/viikko5/health"
$FinalHealth
$FinalHealth.commit -eq $FinalSha
git status
git ls-files
```

SHA-vertailun pitää olla True ja työpuun siisti. Tarkista GitHubin main-haarasta sama commit. Uusin dokumentaatiocommit on myös julkaistava: vanhan version vihreä ajo ei riitä.

Tarkista repositorion tiedostoista ja historiasta, ettei sinne ole päätynyt yksityisiä avaimia, oikeita salasanoja, ympäristötiedostoja tai SQL-dumppeja. `DB_PASSWORD`-muuttujan nimi koodissa tai ohjeessa ei ole salasanavuoto; oikea salainen arvo on. Jos arvo on koskaan ollut commitissa, pelkkä tiedoston poistaminen uusimmasta commitista ei riitä: vaihda vuotanut salaisuus.

Ota lopuksi palvelintodisteet vielä kerran A:lla vaiheessa 17 kuvatulla tavalla, jotta niissä näkyy viimeisin julkaistu SHA. Avaa chat ja dokumentaatio selaimessa uudelleen.

Palautusvalmis työ täyttää tämän taulukon:

| Arviointikohta | Pisteet | Näyttö |
| --- | ---: | --- |
| CI | 1 | Push ja PR testaavat; punaisen testiajon deploy on skipped |
| Automaattinen julkaisu | 2 | Vähintään kaksi eri main-committia on julkaistu onnistuneesti; health vastaa uusinta onnistunutta main-versiota |
| Paikallinen LLM-chat | 1 | Julkinen chat vastaa; malli ja sovellus eivät vastaa julkisissa porteissaan |
| MariaDB-historia | 1 | Viestit tietokannassa, F5 säilyttää historian, erilliset istunnot erillisiä |
| Nginx ja palvelu | 1 | /viikko5/ ja sen resurssit toimivat; snippet ja ei-root-systemd-yksikkö repossa |
| Käyttäjät ja salaisuudet | 1 | Palvelintodisteet, rajatut DB-oikeudet, ympäristötiedoston oikeudet ja Actions Secrets |
| Dokumentaatio ja GitHub | 1 | Täytetty dokumentaatio, komennot/tulosteet, ajolinkit, README ja kuvaava historia |

**Palauta Moodleen kaksi osoitetta**, nykyisellä A:n IP:llä ja tällä uudella repolla:

```text
Chat: http://193.166.24.87/viikko5/
Repository: https://github.com/julaakso25/jlinux-viikko5
```

Älä palauta ZIPiä URL-osoitteiden tilalla. Pidä A, B:n aikaisempi työ, chat ja Actions-putki toiminnassa vertaisarvioinnin ajan.

## Jos jokin vaihe epäonnistuu

| Oire | Tarkista |
| --- | --- |
| SSH aikakatkaistaan | A:n oikea IP, instanssi käynnissä, security group liitetty juuri A:han, TCP/22 ja mahdollinen UFW |
| `Permission denied (publickey)` | Käytetty avain ja ubuntu-tunnus; CI:n julkinen avain oikeassa authorized_keys-tiedostossa |
| `Host key verification failed` Actionsissa | Muodosta SSH_KNOWN_HOSTS uudelleen luotetun oman SSH-yhteyden kautta; älä poista host key -tarkistusta |
| Deploy ei ala | Test-työn pitää onnistua, tapahtuman olla push ja haaran main; Secretsien nimet täsmälleen oikein |
| `nginx -t` epäonnistuu | Oikea server-lohko ja vain yksi viikon 5 include; snippet ei ole kokonainen server-asetus |
| Chat antaa 502 | A:lla `sudo systemctl status jlinux-week5 --no-pager` ja `sudo journalctl -u jlinux-week5 -n 40 --no-pager` |
| Health on 503 | Tarkista `ollama list`, `systemctl status ollama`, `systemctl status mariadb` ja mallin tarkka nimi |
| Mallin vastaus epäonnistuu | Kokeile A:lla `ollama run qwen2.5:0.5b`; tarkista muisti, levyn tila ja Ollaman loki |
| Deploy pysähtyy viikko2/viikko3-tarkistukseen | Aiempi sivu ei vastaa localhostin HTTP-pyynnössä; korjaa vanha sivu tai oikean Nginx-server-lohkon valinta ennen jatkamista |
| Virhe mainitsee read-only-tietokannan | Olet B:llä tai A:n tietokanta on virheellisesti lukutilassa; älä muuta B:n lukutilaa |
| PR-testit epäonnistuvat JSON-muutoksen jälkeen | Korjaa JSON-syntaksi ja aja uusi commit; älä merkitse epäonnistunutta testiä hyväksytyksi |

Vian selvitykseen riittävät virheteksti, palvelun tila ja kyseisen Actions-ajon linkki. Salasanoja, app.env:n sisältöä tai yksityisiä avaimia ei pidä jakaa.

## Lähteet

Tehtävän vaatimukset perustuvat toimittamaasi viikon 5 tehtävänantoon. Toteutuksen taustalla käytetyt viralliset ohjeet:

- [Ollama: Linux-asennus](https://docs.ollama.com/linux)
- [Ollama: chat-rajapinta](https://docs.ollama.com/api/chat)
- [Ollama: qwen2.5:0.5b](https://ollama.com/library/qwen2.5:0.5b)
- [Flask: sovelluksen testaus](https://flask.palletsprojects.com/en/stable/testing/)
- [GitHub: Actions-salaisuudet](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)
- [GitHub: workflow-ajojen rinnakkaisuus](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
- [CSC: cPoudan verkko ja security groupit](https://docs.csc.fi/cloud/pouta/networking/)
- [MariaDB: käyttäjän localhost-rajaus](https://mariadb.com/docs/server/reference/sql-statements/account-management-sql-statements/create-user)
