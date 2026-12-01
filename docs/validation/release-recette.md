# Recette complète de release — 1.0.0 et versions suivantes

Cette recette prépare les sources, qualifie les livrables, publie NuGet et les archives GitHub, puis actualise le wiki. Elle ne constitue pas une preuve d’exécution. L12 et L13 sont clos sur confirmation du porteur le 25 novembre 2026 ; L14 et L15 restent hors périmètre tant qu’ils ne sont pas livrés. La qualification de la version finale reste nécessaire même si ses lots sont clos.

Les blocs utilisent **Bash**, depuis la racine du dépôt : Terminal macOS/Linux ou Git Bash Windows. Python 3 est appelé `python3` ; adapter en `python` si nécessaire. Ne pas copier ces blocs dans PowerShell sans les adapter. Les commandes `gh` nécessitent GitHub CLI. Les tests navigateur nécessitent PowerShell `pwsh` et Chromium ; Docker est nécessaire pour SMTP/LDAP et pour la recette Oracle locale. Installer le SDK exact de `global.json`, Node 24 pour le wiki, Git et les prérequis natifs .NET de l’OS.

## 1. Établir le périmètre et un espace de preuves

Vérifier les changements déjà présents avant toute préparation. Ne pas les écraser ni les inclure aveuglément dans un commit. Choisir les fonctionnalités effectivement livrées et relire les preuves de qualification correspondantes. Ne pas annoncer L14/L15 dans les notes de 1.0.0 s’ils restent non implémentés.

```bash
git status --short
git branch --show-current
git remote -v
dotnet --info
python3 --version
node --version
gh --version
gh auth status

export EW_RELEASE_VERSION=1.0.0
export EW_RELEASE_ROOT="$(mktemp -d -t ew-release.XXXXXX)"
export EW_RELEASE_ROOT="$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$EW_RELEASE_ROOT")"
git rev-parse HEAD > "$EW_RELEASE_ROOT/starting-commit.txt"
dotnet --info > "$EW_RELEASE_ROOT/dotnet-info.txt"
git status --short > "$EW_RELEASE_ROOT/starting-status.txt"
```

Conserver le chemin affiché par `echo "$EW_RELEASE_ROOT"` pour reprendre la recette dans un autre terminal. Cet espace est externe au dépôt ; ne pas y placer de secrets dans les logs. Utiliser une nouvelle branche si nécessaire : `git switch -c codex/release-1.0.0`. Si elle existe déjà, revenir à cette branche plutôt que de la recréer.

Si GitHub CLI n’est pas encore connecté, lancer `gh auth login`, suivre son parcours interactif, puis rejouer `gh auth status`. Les commandes `gh` utilisent le dépôt du remote courant ; vérifier le dépôt ciblé avec `gh repo view` avant les déclenchements de workflows et le tag.

## 2. Mettre à jour les versions automatiquement

```bash
python3 scripts/set-release-version.py "$EW_RELEASE_VERSION" --dry-run
python3 scripts/set-release-version.py "$EW_RELEASE_VERSION" --write
git diff --stat
git diff
python3 scripts/check-release.py
```

Le premier appel affiche les différences sans écrire. Le second applique le plan après validation de tous les fichiers à lire. Le script ne committe, ne tague et ne publie rien. Il aligne le catalogue et son statut (`stable`/`candidate`), la version MSBuild, les références et compatibilités des templates, la distribution de démonstration `Example.Workflow`, le README, les versions de la recette L12 et les pages/exemples du wiki. Les bornes supérieures de compatibilité ne sont pas recalculées : pour une future version majeure, les revoir explicitement.

Les versions métier des modules ne suivent pas le framework. Les ADR, preuves historiques, dépendances tierces et lockfiles restent préservés. Le snapshot public est contrôlé avant modification : toute dérive préalable d’un fichier référencé bloque l’opération. Seuls sa version framework et les empreintes des fichiers modifiés mécaniquement sont recalculées. Cela **ne prouve pas** la compatibilité publique ; celle-ci est testée après publication. Pour les futures montées depuis une stable, les lignes documentaires sans contexte explicite framework/distribution sont laissées à la revue humaine.

Si le snapshot dérive, examiner les sources et les qualifier ; ne pas remplacer arbitrairement les empreintes pour passer le contrôle. Si une interruption survient pendant l’écriture, examiner `git diff` avant de reprendre. Aucun reset automatique des modifications existantes n’est effectué.

## 3. Finaliser les notes et la documentation

Éditer `release/NOTES.md` : le script change le titre/version, mais le texte doit décrire la stable, les évolutions depuis la RC, les nouveautés L11/L12/L13 réellement incluses, les limites, les migrations et les conditions de reprise. Retirer « First public release candidate » et « This is a prerelease » pour 1.0.0. Ne pas inventer de résultats de qualification. Mettre à jour le nombre de packages à partir du catalogue, plutôt qu’une ancienne valeur documentaire.

```bash
python3 -c 'import json; c=json.load(open("release/catalog.json")); print(c["version"], c["status"], len(c["projects"]), "packages")'
rg -n '1\.0\.0-rc\.1|prerelease|release candidate' README.md release templates samples/OrganizationWorkflow wiki/src/content/docs wiki/examples
```

Les occurrences historiques et fixtures de tests ne sont pas des oublis à remplacer. Réviser les pages du wiki qui décrivent encore les nouveautés comme non publiées. Les anciennes preuves doivent garder leur version et leur date. La version propre de la distribution fictive reste une convention de démonstration ; ses packages ne sont pas publiés par le catalogue framework.

**Ordre important pour le wiki :** ses exemples publics consomment NuGet.org. Après le changement de version et avant publication, le job documentaire `public-examples` peut échouer parce que 1.0.0 n’existe pas encore. Ne pas contourner cela avec un feed local présenté comme public. Le workflow de publication dépend de `ci` et `release-candidate`, pas de `documentation`. Rejouer la documentation après publication ; éviter une règle de branche exigeant ce job public pour fusionner le changement de version, ou organiser cette règle avec l’administrateur avant la release.

## 4. Régénérer les lockfiles puis compiler

Les changements de version peuvent modifier les identités et dépendances de projets dans les lockfiles. Les régénérer avec le SDK épinglé, examiner les différences, puis exiger une restauration verrouillée. Ne pas supprimer les lockfiles pour masquer une erreur.

```bash
dotnet restore EnterpriseWorkflow.slnx --force-evaluate
git diff -- '**/packages.lock.json'
dotnet restore EnterpriseWorkflow.slnx --locked-mode
dotnet build EnterpriseWorkflow.slnx --configuration Release --no-restore
python3 -m unittest discover -s tests/cli -p 'test*release*.py'
dotnet test --solution EnterpriseWorkflow.slnx --configuration Release --no-build --no-restore
```

Attendu : zéro erreur, aucun changement inexpliqué de dépendance tierce. Les projets standalone du wiki ne sont pas tous dans la solution ; leurs lockfiles se régénèrent après publication (§10). Certains tests d’intégration sont opt-in : un test ignoré ne vaut pas succès d’intégration.

## 5. Requalifier les parcours fonctionnels

Pour les tests natifs et web locaux, après compilation :

```bash
EW_DEV_LIFECYCLE_TESTS=1 dotnet run --project tests/EnterpriseWorkflow.Cli.Tests --configuration Release --no-build -- -class '*DevelopmentLifecycleTests'
pwsh tests/EnterpriseWorkflow.Web.Playwright.Tests/bin/Release/net10.0/playwright.ps1 install --with-deps chromium
PLAYWRIGHT_TEST_ENABLED=1 dotnet run --project tests/EnterpriseWorkflow.Web.Playwright.Tests --configuration Release --no-build
```

L’installation `--with-deps` peut demander des droits système sous Linux. La CI configure aussi OpenLDAP/LDAPS sur Linux ; laisser cette campagne à la CI si l’environnement local n’est pas préparé. Les parcours complets de marque, permissions, langues et découverte doivent suivre les [recettes L12](l12-recette-porteur.md) et [L13](l13-recette-porteur.md), qui contiennent les commandes et les vérifications manuelles. Utiliser leurs workspaces séparés. La clôture antérieure ne remplace pas une non-régression de release.

Si Oracle fait partie des providers annoncés, utiliser le schéma **jetable** de la recette Oracle Enterprise 19.19. Préparer l’accès à l’image conformément à `tests/oracle/README.md`, puis :

```bash
bash tests/oracle/oracle-test.sh init
bash tests/oracle/oracle-test.sh up
bash tests/oracle/oracle-test.sh test
bash tests/oracle/oracle-test.sh status
bash tests/oracle/oracle-test.sh down
```

`init` prépare le secret local ignoré par Git ; ne pas joindre `.env` aux preuves. `down` conserve les volumes. Ne pas utiliser `reset`/`destroy` sur des données à conserver. Sans Oracle disponible, consigner cette qualification comme manquante et ne pas annoncer sa réussite. Les objectifs de charge/SLA/RPO/RTO ne sont pas des seuils de release imposés ; aucune garantie chiffrée n’est annoncée.

## 6. Valider puis committer les sources candidates

```bash
python3 scripts/check-release.py
git diff --check
git status --short
```

Faire la revue de tous les fichiers, notamment les lockfiles, puis sélectionner explicitement les fichiers validés pour le commit. Exemple pour les fichiers centraux (compléter avec **les fichiers effectivement revus** des templates, exemples, wiki et lockfiles) :

```bash
git add Directory.Build.props release/catalog.json release/NOTES.md
# git add <autres fichiers revus affichés par git status --short>
git diff --cached --stat
git diff --cached
git commit -m "Prepare release 1.0.0"
git status --short
```

Attendu : checkout propre pour construire les artefacts de preuve. Ne pas employer `git add .` si d’autres travaux sont présents. Pour une branche de préparation, pousser et fusionner par la procédure habituelle. Choisir le remote constaté au §1 (ce checkout utilise habituellement `github`, la CI utilise `origin`) :

```bash
export EW_RELEASE_REMOTE=github
git push -u "$EW_RELEASE_REMOTE" HEAD
```

Après revue/fusion, revenir sur le commit de `main` à publier :

```bash
git fetch "$EW_RELEASE_REMOTE" main
git switch main
git pull --ff-only "$EW_RELEASE_REMOTE" main
git status --short
git rev-parse HEAD > "$EW_RELEASE_ROOT/release-commit.txt"
python3 scripts/check-release.py
```

## 7. Construire et tester les packages exacts sans publier

Depuis ce commit propre :

```bash
dotnet restore EnterpriseWorkflow.slnx --locked-mode
python3 scripts/prepare-release.py "$EW_RELEASE_ROOT/nuget" --public
python3 scripts/third-party-notices.py "$EW_RELEASE_ROOT/third-party"
EW_QUALIFICATION_FEED="$EW_RELEASE_ROOT/nuget" bash scripts/qualify-l9.sh "$EW_RELEASE_ROOT/local-consumption" local
bash scripts/qualify-l9-browser.sh "$EW_RELEASE_ROOT/local-consumption"
```

Chaque sortie doit être nouvelle. `prepare-release.py` construit tous les packages du catalogue et vérifie identités, versions, dépendances internes, README/licence et absence de certains fichiers locaux interdits. Il écrit `manifest.json` avec SHA-256, commit, SDK et état du checkout. Vérifier `workingTreeDirty: false` ; examiner les licences transitives et les configurations, sans considérer ce scan comme une preuve d’absence de secret.

Le mode `local` ci-dessus consomme les packages exacts du feed candidat avec des caches/outils/templates isolés. Le script navigateur nécessite Docker pour SMTP et utilise des ports locaux : arrêter les autres instances de test si conflit.

## 8. Construire et tester les archives sur leur OS réel

Sur chaque machine native, reprendre le **même commit** et la même version. Choisir le RID correspondant : `linux-x64`, `win-x64`, `osx-arm64`. Les archives framework-dependent nécessitent ASP.NET Core 10 ; les autonomes conservent des prérequis natifs OS. Aucun trimming/AOT.

```bash
export EW_RELEASE_RID=osx-arm64
python3 scripts/archive-kernel.py "$EW_RELEASE_RID" "$EW_RELEASE_ROOT/kernel-fdd"
python3 scripts/archive-kernel.py "$EW_RELEASE_RID" "$EW_RELEASE_ROOT/kernel-scd" --self-contained
dotnet run --project src/EnterpriseWorkflow.Cli --configuration Release --no-launch-profile -- pack samples/LeaveRequest.Module --configuration Release --output "$EW_RELEASE_ROOT/sample"
export EW_RELEASE_MODULE="$(python3 -c 'from pathlib import Path; import sys; p=list(Path(sys.argv[1]).glob("*/*/module.json")); assert len(p)==1, p; print(p[0].parent)' "$EW_RELEASE_ROOT/sample")"

for archive in "$EW_RELEASE_ROOT"/kernel-*/*.zip "$EW_RELEASE_ROOT"/kernel-*/*.tar.gz; do
  if [ -f "$archive" ]; then
    python3 scripts/qualify-kernel.py "$archive" --module "$EW_RELEASE_MODULE"
  fi
done
```

Le script vérifie les empreintes, extrait, migre/initialise une base SQLite jetable, lance le Kernel et teste une sauvegarde/restauration à froid. Une compilation croisée seule ne qualifie pas l’OS cible. Conserver les logs ; `qualified: false` dans le manifeste initial ne devient pas automatiquement `true`. Les scénarios d’attente/reprise métier et les autorisations se vérifient également dans les recettes fonctionnelles. La CI candidate reproduit la préparation des six archives sur les trois OS.

## 9. Exécuter les workflows candidats, puis publier

Vérifier dans GitHub que l’environnement `nuget-release` et la politique NuGet Trusted Publishing autorisent le workflow `publish-release.yml` avec le propriétaire du catalogue. Ne pas ajouter de clé API au dépôt. Lire les droits et prérequis dans [le guide NuGet](../l10-nuget-setup.md).

`ci.yml` ne possède pas de déclencheur manuel. La CI démarre au push/fusion de `main` ; la suivre ainsi :

```bash
gh run list --workflow ci.yml --branch main --limit 5
gh workflow run release-candidate.yml --ref main
gh run list --workflow release-candidate.yml --branch main --limit 5
```

Pour chaque workflow, relever l’ID du run correspondant au SHA de `release-commit.txt`, puis suivre/télécharger ses résultats (remplacer `123456789` par cet ID) :

```bash
export EW_RELEASE_RUN_ID=123456789
gh run view "$EW_RELEASE_RUN_ID"
gh run watch "$EW_RELEASE_RUN_ID" --exit-status
gh run download "$EW_RELEASE_RUN_ID" --dir "$EW_RELEASE_ROOT/candidate-ci-$EW_RELEASE_RUN_ID"
```

Si un correctif est nécessaire, revenir aux étapes concernées sur le nouveau commit. Ne pas taguer un commit différent de celui examiné sans refaire la qualification pertinente. Quand tous les contrôles sont acquis et que la décision de publication est prise, vérifier que la version n’est pas déjà publique, puis créer/pousser le tag :

```bash
git status --short
git fetch "$EW_RELEASE_REMOTE" main --tags
git merge-base --is-ancestor HEAD "$EW_RELEASE_REMOTE/main"
python3 scripts/check-release.py
git tag --list "v$EW_RELEASE_VERSION"
gh release list --limit 10
# Continuer uniquement si le tag/version n'existe pas et HEAD est le commit validé.
git tag -a "v$EW_RELEASE_VERSION" -m "Enterprise Workflow $EW_RELEASE_VERSION"
git push "$EW_RELEASE_REMOTE" "v$EW_RELEASE_VERSION"
gh run list --workflow publish-release.yml --limit 5
```

**Le push du tag déclenche la publication réelle.** Le workflow contrôle tag/version/appartenance à `main`, relance CI et candidats, publie NuGet, attend l’indexation, teste la consommation publique sur les trois OS, puis crée la GitHub Release avec six archives, manifeste et checksums. `v1.0.0` est automatiquement une release stable ; un tag avec suffixe est marqué préversion. Le workflow reconstruit ses propres artefacts et publie ceux-ci, pas le dossier local du §7.

Suivre le run de publication avec `gh run watch ID --exit-status`. Consulter `gh run view ID --log-failed` en cas d’échec. En reprise, relancer les **jobs échoués du même run** pour conserver les artefacts :

```bash
export EW_RELEASE_PUBLISH_RUN_ID=123456789
gh run rerun "$EW_RELEASE_PUBLISH_RUN_ID" --failed
gh run watch "$EW_RELEASE_PUBLISH_RUN_ID" --exit-status
```

Ne pas déplacer un tag public ni remplacer un package publié. La reprise NuGet compare le contenu avant d’accepter une version déjà présente ; un contenu différent exige une nouvelle version. Si NuGet est publié mais la recette publique échoue, la version est déjà publique : diagnostiquer, puis reprendre le run ou préparer une version corrective. Ne pas annoncer une release entièrement qualifiée avant le succès final.

## 10. Consommer la version publique et finaliser le wiki

Après indexation NuGet et succès du workflow :

```bash
bash scripts/qualify-l9.sh "$EW_RELEASE_ROOT/public-consumption" public
gh release view "v$EW_RELEASE_VERSION"
gh release download "v$EW_RELEASE_VERSION" --dir "$EW_RELEASE_ROOT/published"
```

Le mode `public` utilise exclusivement NuGet.org pour le framework, un cache neuf et des outils/templates isolés. Il ne doit pas utiliser de feed local. Vérifier les archives téléchargées contre `SHA256SUMS`, par exemple sur macOS/Linux :

```bash
(cd "$EW_RELEASE_ROOT/published" && shasum -a 256 -c SHA256SUMS)
```

Sous Git Bash avec `sha256sum`, utiliser `sha256sum -c SHA256SUMS`. Ne pas confondre ces empreintes d’archives avec celles des packages dans le manifeste NuGet.

Maintenant que les packages existent, actualiser et qualifier les exemples standalone du wiki :

```bash
dotnet restore wiki/examples/LeaveRequest/LeaveRequest.csproj --force-evaluate
dotnet build wiki/examples/LeaveRequest/LeaveRequest.csproj --configuration Release --no-restore
dotnet restore wiki/examples/OrganizationSecurity/OrganizationSecurity.csproj --force-evaluate
dotnet build wiki/examples/OrganizationSecurity/OrganizationSecurity.csproj --configuration Release --no-restore
git diff -- '**/packages.lock.json'
dotnet restore wiki/examples/LeaveRequest/LeaveRequest.csproj --locked-mode
dotnet restore wiki/examples/OrganizationSecurity/OrganizationSecurity.csproj --locked-mode
node wiki/scripts/check-examples.mjs
npm --prefix wiki ci
node --test wiki/scripts/check-examples.test.mjs
npm --prefix wiki run check
npm --prefix wiki run build
```

Relire les changements des lockfiles, les committer/pousser par la procédure de revue habituelle, sans déplacer le tag de release. Le workflow documentaire compile, empaquette et vérifie aussi le sample standalone avec les packages publics. Déclencher/rejouer ce workflow après publication :

```bash
gh workflow run documentation.yml --ref main
gh run list --workflow documentation.yml --branch main --limit 5
# Avec l'ID relevé : gh run watch ID --exit-status
```

Attendu : build, source-examples, public-examples et déploiement Pages réussis ; vérifier le wiki publié et les liens d’installation. Le snapshot mis à jour au §2 ne remplace pas ce résultat.

## 11. Remettre les preuves et préparer le déploiement d’une installation

Consigner dans un compte rendu : version/tag/SHA, SDK, OS/CPU, providers, commandes et résultats, tests ignorés et motifs, liens des runs CI/NuGet/GitHub Release/wiki, manifestes/checksums, anomalies et décision de publication. Garder les preuves de chaque OS et la restauration Oracle si elle est annoncée. Ne pas joindre secrets, cookies ou bases métier.

La publication du framework n’effectue pas le déploiement dans une entreprise. Pour chaque installation : choisir l’archive qualifiée, vérifier les hashes, préparer configuration/secrets/droits, arrêter les workers, sauvegarder l’ensemble cohérent, déployer dans un nouveau répertoire, appliquer les migrations explicitement, démarrer et vérifier connexion/readiness/permissions et reprise d’une instance en attente. Les commandes concrètes de l’hôte et les procédures de configuration sont dans [le guide d’installation](../../wiki/src/content/docs/operations/install.md), les règles de sauvegarde/restauration dans [le runbook](../operations.md).

Ne pas effacer les anciens modules : la rétention actuelle reste applicable jusqu’à L14. Un retour binaire après migration n’est pas un rollback garanti ; restaurer un ensemble cohérent testé. La recette de release ne crée pas de service système ni de configuration métier propre à l’installation.
