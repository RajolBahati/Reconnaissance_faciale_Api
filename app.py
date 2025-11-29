# Fichier app.py
from flask import Flask, request, jsonify
import base64
import io
from PIL import Image
import numpy as np

# Importation des fonctions d'abstraction
from model_service import enroll_face, recognize_face

app = Flask(__name__)

# --- Fonction Utile pour décoder l'image ---
def decode_image(base64_string: str):
    """Décode une chaîne Base64 en un tableau NumPy/Pillow Image."""
    try:
        # Supprime le préfixe si présent (ex: "data:image/jpeg;base64,")
        if ',' in base64_string:
            _, base64_string = base64_string.split(',', 1)
        
        # Décodage en bytes
        image_bytes = base64.b64decode(base64_string)
        
        # Conversion des bytes en Image PIL
        image = Image.open(io.BytesIO(image_bytes))
        
        # Conversion en tableau NumPy (souvent nécessaire pour les modèles ML)
        return np.array(image)
        
    except Exception as e:
        print(f"Erreur lors du décodage de l'image : {e}")
        return None

# =========================================================
# ENDPOINT 1 : ENRÔLEMENT (AJOUT D'UN NOUVEAU VISAGE)
# =========================================================
@app.route('/api/v1/enroll', methods=['POST'])
def enroll_user():
    # 1. Extraction et validation des données JSON
    data = request.get_json()
    image_b64 = data.get('image_data')
    user_id = data.get('user_id')

    if not image_b64 or not user_id:
        return jsonify({
            "status": "error",
            "message": "Les champs 'image_data' et 'user_id' sont requis."
        }), 400

    # 2. Décodage de l'image
    image_array = decode_image(image_b64)
    if image_array is None:
        return jsonify({
            "status": "error",
            "message": "Le format de l'image (Base64) est invalide."
        }), 400

    # 3. Appel au service du Modèle
    enroll_successful = enroll_face(user_id, image_array)

    # 4. Préparation et envoi de la réponse
    if enroll_successful:
        return jsonify({
            "status": "success",
            "message": f"Utilisateur {user_id} enrôlé avec succès."
        }), 201 # 201 Created
    else:
        return jsonify({
            "status": "error",
            "message": "Échec de l'enrôlement (visage non détecté ou erreur interne)."
        }), 500


# =========================================================
# ENDPOINT 2 : RECONNAISSANCE (AUTHENTIFICATION/IDENTIFICATION)
# =========================================================
@app.route('/api/v1/recognize', methods=['POST'])
def recognize_user():
    # 1. Extraction et validation des données JSON
    data = request.get_json()
    image_b64 = data.get('image_data')

    if not image_b64:
        return jsonify({
            "status": "error",
            "message": "Le champ 'image_data' est requis."
        }), 400

    # 2. Décodage de l'image
    image_array = decode_image(image_b64)
    if image_array is None:
        return jsonify({
            "status": "error",
            "message": "Le format de l'image (Base64) est invalide."
        }), 400
        
    # 3. Appel au service du Modèle
    user_id, confidence = recognize_face(image_array)

    # 4. Préparation et envoi de la réponse
    if user_id:
        return jsonify({
            "status": "success",
            "message": "Visage reconnu",
            "user_id": user_id,
            "confidence_score": round(confidence, 4)
        }), 200
    else:
        return jsonify({
            "status": "unauthorized",
            "message": "Visage non reconnu dans la base de données.",
            "user_id": None
        }), 401 # 401 Unauthorized (Non autorisé)


if __name__ == '__main__':
    # Lancez l'API sur le port 5000 (le port par défaut de Flask)
    # Pour la production, vous utiliserez un serveur WSGI comme Gunicorn
    app.run(host='0.0.0.0', port=5000, debug=True)