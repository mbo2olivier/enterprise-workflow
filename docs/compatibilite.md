# Compatibilité et distribution

Date de vérification documentaire : 4 octobre 2026. La combinaison de développement macOS ARM64, client .NET 10/ODP.NET et serveur Oracle Enterprise 19.19 Linux ARM64 en conteneur est qualifiée pour les scénarios de persistance L3b. L’extension LDAP est qualifiée contre OpenLDAP 2.6 réel en LDAPS sur le runner Linux GitHub Actions. Les distributions complètes du produit ne sont pas encore qualifiées. Les décisions produit et les capacités annoncées par les éditeurs restent distinctes des résultats de tests.

## Base vérifiée

.NET 10 est une version LTS. Les distributions Microsoft comprennent notamment Windows x86/x64, Linux et macOS x64/ARM64 ; le support dépend des versions d’OS. [Politique .NET](https://dotnet.microsoft.com/en-us/platform/support/policy), [téléchargements .NET 10](https://dotnet.microsoft.com/en-us/download/dotnet/10.0), [OS supportés](https://github.com/dotnet/core/blob/main/release-notes/10.0/supported-os.md).

Oracle documente ODP.NET Core en 64 bits, Oracle Database 19c minimum et macOS ARM64. Le support .NET 10 commence à ODP.NET Core 23.26.0 ; EF Core 10 nécessite un provider Oracle compatible. Cela ne qualifie ni Win x86 ni macOS Intel pour cet adaptateur. [Prérequis ODP.NET](https://docs.oracle.com/en/database/oracle/oracle-database/26/odpnt/InstallSystemRequirements.html), [prérequis EF Oracle](https://docs.oracle.com/en/database/oracle/oracle-database/26/odpnt/InstallEFCoreRequirements.html).

Le porteur accepte ces restrictions : support distinct par adaptateur. Oracle 19c est le minimum produit confirmé, pas une revendication de compatibilité déjà testée avec toute version supérieure.

## Matrice cible

| RID candidat | Intention de distribution | SQLite | Oracle | Condition avant annonce de support |
| --- | --- | --- | --- | --- |
| win-x86 | Demandée, faisabilité à vérifier | À qualifier | Exclu du périmètre accepté | OS Windows pris en charge, dépendances natives et tests en processus x86 |
| win-x64 | Cible principale Windows | À qualifier | À qualifier | OS commun aux dépendances ; serveur Oracle 19c au minimum testé |
| linux-x64 | Première cible Linux proposée | À qualifier | À qualifier | Distribution/version explicitement choisies dans l’intersection des supports |
| linux-arm64 | Extension de matrice à évaluer | Non promis | Non promis | Runners, dépendances et support du provider vérifiés |
| linux-musl-x64 | Variante Alpine différée | Non promis | Non promis | libc et dépendances natives qualifiées séparément |
| osx-arm64 | Première cible macOS proposée | À qualifier | À qualifier | Version macOS compatible avec .NET et provider, accès à Oracle réel |
| osx-x64 | Cible macOS Intel proposée | À qualifier | Non revendiqué | SQLite et modules testés sur machine Intel |

## Matrice LDAP L5a

| Environnement | Niveau de preuve | Transport et capacités |
| --- | --- | --- |
| Linux GitHub Actions | Qualification réelle acquise contre OpenLDAP 2.6 épinglé | LDAPS, CA dédiée, bind, recherche, groupes, statut, identité stable après renommage, panne et refus du mauvais nom |
| macOS ARM64 local | Qualification réelle partielle contre OpenLDAP | LDAP clair sélectionné explicitement ; chaîne LDAPS vérifiée par OpenSSL, mais injection de la CA non qualifiée dans la pile LDAP native |
| Windows et macOS CI | Contrats seulement | Tests unitaires/contractuels ; aucune instance LDAP réelle bloquante |

Cette matrice ne revendique ni Active Directory, ni StartTLS, ni groupes imbriqués. Un RID ne décrit pas à lui seul le support d’Oracle, de LDAP ou d’un module tiers. Les distributions Linux non listées dans une release restent non qualifiées, même si une compilation réussit.

## Artefacts proposés

- Packages `EnterpriseWorkflow.*` : bibliothèques ciblant net10.0 ; identifiants publics à réserver.
- Modèles de projet et outil CLI local épinglé : noms à choisir.
- Archives du Host par RID, avec configurations d’exemple sans secret.
- Modules métier séparés : manifeste, assemblies, dépendances et assets.

Proposer un profil SQLite autonome pour la découverte, et un profil Oracle sur plateformes compatibles. Le mécanisme exact de sélection des providers reste à fixer ; aucune dépendance Oracle chargée obligatoirement dans le profil Win x86.

Une publication autonome inclut le runtime et nécessite sa mise à jour lors des correctifs. Une publication dépendante du runtime nécessite le runtime ASP.NET Core compatible sur l’hôte. L’option de publication sera toujours explicite. Ni conteneur, ni service système, ni reverse proxy imposé au Core.

## Critères de release

Pour chaque artefact : version, commit source, SDK, dépendances verrouillées, RID/OS testés, providers/connecteurs qualifiés, empreinte et instructions d’installation. Exécuter le binaire produit, charger un module externe, réaliser une attente/reprise et valider le provider annoncé. Cross-compilation seule insuffisante.

Commencer sans trimming ni Native AOT afin d’éprouver le chargement dynamique ; réévaluer uniquement sur preuves. Signature/notarisation et hébergement des releases restent à décider. Aucune licence ni réservation NuGet n’a été effectuée.

## Environnement observé

Les lots L1 à L3b ont été compilés avec le SDK .NET `10.0.401` sur macOS 26.3 ARM64. SQLite a été testé sur fichiers locaux et Oracle via Oracle Entity Framework Core `10.23.26301` contre Oracle Free `23.26.3` puis Oracle Enterprise `19.19.0.0.0` Linux ARM64 en conteneur. L5a est qualifié sur OpenLDAP 2.6 réel par le job Linux GitHub Actions confirmé le 4 octobre 2026. Ces preuves qualifient leurs adaptateurs dans les environnements cités ; elles ne qualifient ni un artefact de distribution, ni les autres lignes de la matrice, ni Active Directory.


## L11 — évolution en cours

Les contrats optionnels d’identité et de seconde authentification sont ajoutés aux abstractions existantes. Les constructeurs historiques des sessions, les signatures des stores et les libellés littéraux sont conservés. Les métadonnées de traduction absentes sont omises du JSON pour préserver les anciennes définitions ; les traductions ne sont jamais résolues au moment du hash. Les nouvelles déclarations et traductions sont publiées dans un nouvel artefact de module, sans remplacer les versions historiques.

Les migrations de sécurité ajoutent les préférences de langue et l’assurance des sessions. Les sessions historiques reçoivent `SecondFactorVerified=false` : elles restent utilisables avec l’authentification simple mais nécessitent une reconnexion si le second facteur est activé. Le déploiement normal valide les schémas et exige l’application explicite des migrations avant démarrage. Qualification et limites : [L11](evidence/l11.md). Aucun numéro de package déjà publié ne doit être réutilisé pour diffuser ces changements.

## L12 — runtime de distribution

Le module peut annoncer une cible et une plage NuGet/SemVer dans `runtime`. L’hôte compare sa release complète avant activation, sans versions par service. Les anciens manifestes sans ce champ restent acceptés par défaut, avec leurs hashes historiques ; `RequireRuntimeDeclaration` permet un refus explicite. Les nouvelles déclarations participent au hash. Les lecteurs antérieurs stricts peuvent refuser le champ ajouté : les nouveaux artefacts doivent cibler un runtime L12 compatible. Aucune migration de base nouvelle ; la marque est résolue par composition. Le nouveau package `EnterpriseWorkflow.Cli.Core` doit figurer dans la prochaine release sans réutiliser un numéro déjà publié.

## L13 dans les sources ; L14 encore spécifié

L13 conserve la liste historique `Modules:Directories` uniquement comme fallback lorsqu’aucune racine `Modules:RootDirectory` n’est configurée. Avec une racine, la liste est ignorée sans fusion ; les API explicites du loader restent disponibles. Les manifestes et hashes d’artefacts ne sont pas modifiés par la seule découverte.

L14 modifiera la réconciliation et préparera une consultation historique sans ancien code ; les migrations et le rattrapage des bases existantes devront être explicitement définis avant code. L13 n’autorise aucun retrait d’artefact actuellement requis : les garanties de retrait de L14 ne sont pas encore livrées. L13 est clos le 25 novembre 2026 sur confirmation du porteur et réussite de la CI. Références : [L13](l13-spec.md), [L14](l14-spec.md), ADR 0031. Studio passe en L15.
