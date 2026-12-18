# SmartLogi end-to-end demo

Run the API and database first, with migrations applied. These Bash `curl`
examples assume `BASE` is the API URL. Set each ID variable to the ID returned
by the preceding create request. Use a fresh database or change unique sample
values before repeating the demo.

```bash
BASE=http://localhost:8000
```

## 1. Create a zone

Zones currently do not enforce a role. The manager header is included for clarity.

```bash
curl -X POST "$BASE/zones/" \
  -H "Content-Type: application/json" -H "X-Role: manager" \
  -d '{"name":"Demo Casablanca","postal_code":"20999"}'
```

Set `ZONE_ID` to the returned `id` (for example, `ZONE_ID=1`).

## 2. Create a courier, client, and recipient

```bash
curl -X POST "$BASE/couriers" \
  -H "Content-Type: application/json" -H "X-Role: manager" \
  -d "{\"first_name\":\"Samir\",\"last_name\":\"Demo\",\"phone\":\"0600000091\",\"vehicle\":\"Van\",\"zone_id\":$ZONE_ID}"
```

Set `COURIER_ID` to the returned `id`.

```bash
curl -X POST "$BASE/clients" \
  -H "Content-Type: application/json" -H "X-Role: manager" \
  -d '{"first_name":"Laila","last_name":"Demo","email":"laila.demo@example.test","phone":"0600000092","address":"1 Rue Démo"}'
```

Set `CLIENT_ID` to the returned `id`.

```bash
curl -X POST "$BASE/recipients" \
  -H "Content-Type: application/json" -H "X-Role: manager" \
  -d '{"first_name":"Nabil","last_name":"Demo","email":"nabil.demo@example.test","phone":"0600000093","address":"2 Rue Démo"}'
```

Set `RECIPIENT_ID` to the returned `id`.

## 3. Client creates a parcel

```bash
curl -X POST "$BASE/parcels" \
  -H "Content-Type: application/json" -H "X-Role: client" -H "X-User-Id: $CLIENT_ID" \
  -d "{\"description\":\"Demo parcel\",\"weight\":1.2,\"destination_city\":\"Casablanca\",\"recipient_id\":$RECIPIENT_ID,\"zone_id\":$ZONE_ID}"
```

Set `PARCEL_ID` and `TRACKING_NUMBER` to the returned `id` and `tracking_number`.

## 4. Assign the courier and show an invalid transition

Assign the courier as manager:

```bash
curl -X PATCH "$BASE/parcels/$PARCEL_ID/assign" \
  -H "Content-Type: application/json" -H "X-Role: manager" \
  -d "{\"courier_id\":$COURIER_ID}"
```

Now the assigned courier's `CREATED -> STORED` transition is invalid and should return HTTP 422:

```bash
curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Content-Type: application/json" -H "X-Role: courier" -H "X-User-Id: $COURIER_ID" \
  -d '{"status":"STORED"}'
```

## 5. Courier advances the parcel

Each request should return HTTP 200. The courier must be assigned to this parcel.

```bash
curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Content-Type: application/json" -H "X-Role: courier" -H "X-User-Id: $COURIER_ID" \
  -d '{"status":"COLLECTED","comment":"Colis collecté."}'

curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Content-Type: application/json" -H "X-Role: courier" -H "X-User-Id: $COURIER_ID" \
  -d '{"status":"STORED","comment":"Colis enregistré au dépôt."}'

curl -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Content-Type: application/json" -H "X-Role: courier" -H "X-User-Id: $COURIER_ID" \
  -d '{"status":"IN_TRANSIT","comment":"Colis en transit."}'

curl -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Content-Type: application/json" -H "X-Role: courier" -H "X-User-Id: $COURIER_ID" \
  -d '{"status":"OUT_FOR_DELIVERY","comment":"En cours de livraison."}'
```

Attempting delivery without proof returns HTTP 422:

```bash
curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Content-Type: application/json" -H "X-Role: courier" -H "X-User-Id: $COURIER_ID" \
  -d '{"status":"DELIVERED"}'
```

Supply a proof path (a plain string; this endpoint does not upload files):

```bash
curl -i -X PATCH "$BASE/parcels/$PARCEL_ID/status" \
  -H "Content-Type: application/json" -H "X-Role: courier" -H "X-User-Id: $COURIER_ID" \
  -d '{"status":"DELIVERED","delivery_proof_path":"proofs/demo-signature.png","comment":"Réception confirmée."}'
```

## 6. Recipient tracks the parcel and reads its history

Tracking is public; the recipient headers are optional for this endpoint.

```bash
curl "$BASE/parcels/track/$TRACKING_NUMBER" \
  -H "X-Role: recipient" -H "X-User-Id: $RECIPIENT_ID"

curl "$BASE/parcels/$PARCEL_ID/history" \
  -H "X-Role: recipient" -H "X-User-Id: $RECIPIENT_ID"
```

## 7. Ask the chatbot

Configure a provider API key in `.env` before this request.

```bash
curl -X POST "$BASE/chatbot/chat" \
  -H "Content-Type: application/json" -H "X-Role: recipient" -H "X-User-Id: $RECIPIENT_ID" \
  -d '{"message":"Comment suivre mon colis ?","history":[]}'
```
