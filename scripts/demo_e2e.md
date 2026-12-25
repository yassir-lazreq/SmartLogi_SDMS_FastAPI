# JWT-authenticated end-to-end demo

Start the database, apply migrations, and seed demo accounts:

```bash
docker compose up -d db
alembic upgrade head
python -m scripts.seed
docker compose up -d api
```

These Bash examples use `curl` and `jq`. The seeded courier account is already
linked to a courier profile; the API has no separate courier-account creation
endpoint. The new zone below demonstrates manager access. For the parcel
workflow, use the seeded courier's zone so courier assignment passes validation.

```bash
BASE=http://localhost:8000
MANAGER_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"manager@smartlogi.example","password":"SmartLogiManager123!"}' |
  jq -r .access_token)
COURIER_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"rachid.mansour@smartlogi.example","password":"SmartLogiCourier123!"}' |
  jq -r .access_token)
```

## 1. Register, login, and inspect the client account

```bash
curl -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"demo.client@example.test","password":"DemoClient123!","first_name":"Salma","last_name":"Demo","phone":"0600000092","address":"1 Rue Démo"}'

CLIENT_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"demo.client@example.test","password":"DemoClient123!"}' |
  jq -r .access_token)

curl "$BASE/auth/me" -H "Authorization: Bearer $CLIENT_TOKEN"
```

## 2. Manager creates a zone, recipient, and reads the courier profile

```bash
curl -X POST "$BASE/zones/" \
  -H "Authorization: Bearer $MANAGER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Demo Casablanca","postal_code":"20999"}'

curl -X POST "$BASE/recipients" \
  -H "Authorization: Bearer $MANAGER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"first_name":"Nabil","last_name":"Demo","email":"nabil.demo@example.test","phone":"0600000093","address":"2 Rue Démo"}'

COURIER=$(curl -s "$BASE/couriers?q=%2B212633000001" \
  -H "Authorization: Bearer $MANAGER_TOKEN")
COURIER_ID=$(echo "$COURIER" | jq -r '.items[0].id')
ZONE_ID=$(echo "$COURIER" | jq -r '.items[0].zone_id')
RECIPIENT_ID=$(curl -s "$BASE/recipients?q=nabil.demo@example.test" \
  -H "Authorization: Bearer $MANAGER_TOKEN" | jq -r '.items[0].id')
CLIENT_ID=$(curl -s "$BASE/clients?q=demo.client@example.test" \
  -H "Authorization: Bearer $MANAGER_TOKEN" | jq -r '.items[0].id')
```

## 3. Client creates a parcel; manager assigns courier

```bash
PARCEL=$(curl -s -X POST "$BASE/parcels" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"description\":\"Demo parcel\",\"weight\":1.2,\"destination_city\":\"Casablanca\",\"recipient_id\":$RECIPIENT_ID,\"zone_id\":$ZONE_ID}")
PARCEL_ID=$(echo "$PARCEL" | jq -r .id)
TRACKING_NUMBER=$(echo "$PARCEL" | jq -r .tracking_number)

curl -X PATCH "$BASE/parcels/$PARCEL_ID/assign" \
  -H "Authorization: Bearer $MANAGER_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"courier_id\":$COURIER_ID}"
```

## 4. Courier updates status

This invalid `CREATED -> STORED` transition returns HTTP 422:

```bash
curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Authorization: Bearer $COURIER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"STORED"}'
```

Advance through valid statuses:

```bash
curl -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Authorization: Bearer $COURIER_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"COLLECTED","comment":"Colis collecté."}'
curl -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Authorization: Bearer $COURIER_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"STORED","comment":"Colis enregistré au dépôt."}'
curl -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Authorization: Bearer $COURIER_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"IN_TRANSIT","comment":"Colis en transit."}'
curl -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Authorization: Bearer $COURIER_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"OUT_FOR_DELIVERY","comment":"En cours de livraison."}'
```

Delivery without proof returns HTTP 422. Adding a proof path allows delivery
(the value is a string; this API does not upload files):

```bash
curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Authorization: Bearer $COURIER_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"DELIVERED"}'
curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Authorization: Bearer $COURIER_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"DELIVERED","delivery_proof_path":"proofs/demo-signature.png","comment":"Réception confirmée."}'
```

## 5. Public tracking, protected history, and chatbot

The recipient does not need an account to track the parcel. Parcel history
requires an authenticated owner, assigned courier, or manager:

```bash
curl "$BASE/parcels/track/$TRACKING_NUMBER"
curl "$BASE/public/colis/$PARCEL_ID/statut"
curl "$BASE/parcels/$PARCEL_ID/history" \
  -H "Authorization: Bearer $CLIENT_TOKEN"
```

The chatbot is public:

```bash
curl -X POST "$BASE/chatbot/chat" \
  -H "Content-Type: application/json" \
  -d '{"message":"Comment suivre mon colis ?","history":[]}'
```
