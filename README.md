# AmbuLink — Test PFE ING-06

**Candidat : Jasser Souissi**

API FastAPI, PostgreSQL et proposition de déploiement. Toutes les données de démonstration sont fictives.

## Démarrage local

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

- API : <http://127.0.0.1:8000/docs> · État : `/health`, `/ready` · Métriques : `/metrics`
- Sauvegarde de démonstration : `docker compose run --rm backup`
- Arrêt : `docker compose down` (le volume PostgreSQL est conservé).

Compose, FastAPI et PostgreSQL sont implémentés pour la démonstration. L'API
utilise un compte PostgreSQL distinct, limité à la lecture et à l'insertion.
Le compte `POSTGRES_USER` sert à l'initialisation et à la sauvegarde. Les
identifiants de `.env.example` sont fictifs et réservés au développement.
`db/init.sql` est exécuté uniquement à la création d'un volume vide.

## Plan de déploiement — proposition (une page)

**Hypothèses et objectifs.** 500 ambulances × une position / 5 s ≈ **100
écritures/s, 8,6 M positions/jour**. C'est un ordre de grandeur à confirmer
avant dimensionnement. Objectifs de discussion, non mesurés par cette démo :
disponibilité 99,9 %, RPO ≤ 5 min, RTO ≤ 1 h.

**Environnements.** En développement, Compose et données fictives rendent la
stack facile à lancer ; `.env` reste local et ignoré par Git. Staging utilise
Kubernetes et des données synthétiques pour rapprocher les validations de la
production. En production, Kubernetes multi-zone n'est justifié que si le SLO
et le budget le requièrent ; PostgreSQL managé évite d'exploiter soi-même la
haute disponibilité. Utiliser un gestionnaire de secrets. La CI actuelle
valide Compose et construit l'image ; construire une image par commit puis
promouvoir le même artefact entre environnements, sans le reconstruire.

**Mise à l'échelle.** L'API est sans état : la placer derrière un Ingress et
ajuster ses réplicas selon la charge. L'HPA démarre sur CPU ; des métriques de
requêtes ne seront ajoutées qu'après avoir défini un seuil utile. Pour la base,
commencer par une taille verticale adaptée et budgéter les connexions
(`réplicas × pool` sous la limite PostgreSQL). Partitionner les positions par
temps et archiver selon une durée de conservation décidée avec le métier.
Réplica de lecture, PgBouncer ou file d'ingestion ajoutent de l'exploitation :
ne les introduire que si les mesures montrent le besoin.

**Supervision.** `/health` vérifie le processus ; `/ready` vérifie la base ;
`/metrics` expose les métriques de l'API. En production, Prometheus/Grafana et
un exporter PostgreSQL rendent visibles latence, erreurs, connexions et disque.
Centraliser les logs et alerter sur les SLO, la saturation et l'ancienneté des
positions. Les endpoints sont implémentés ; la collecte, les dashboards et les
alertes sont des choix de déploiement, pas des composants livrés ici.

**Sauvegardes et reprise.** La démo fournit un `pg_dump` ponctuel. Pour viser
le RPO proposé, utiliser en production des sauvegardes gérées et l'archivage
continu WAL (PITR), avec copie chiffrée indépendante et rétention convenue.
Restaurer régulièrement dans un environnement isolé pour vérifier les données
et mesurer le RTO. Les positions GPS sont sensibles : limiter les accès,
chiffrer les échanges et définir leur durée de conservation.

**Limites.** Kubernetes, authentification, TLS, migrations, collecte centralisée
et sauvegardes continues ne sont pas implémentés. Compose est une démo locale,
pas une prétention de production.
