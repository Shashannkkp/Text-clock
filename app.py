from flask import Flask, render_template, request, send_file, jsonify
from PIL import Image
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes
import base64
import io
import os
import hashlib

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload


# ──────────────────────────────────────────────
#  AES ENCRYPTION / DECRYPTION
# ──────────────────────────────────────────────

def derive_key(password: str) -> bytes:
    """Derive a 32-byte AES key from a password using SHA-256."""
    return hashlib.sha256(password.encode()).digest()


def aes_encrypt(message: str, password: str) -> bytes:
    """Encrypt a message with AES-CBC and return IV + ciphertext."""
    key = derive_key(password)
    iv = get_random_bytes(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    ciphertext = cipher.encrypt(pad(message.encode('utf-8'), AES.block_size))
    return iv + ciphertext  # prepend IV for decryption


def aes_decrypt(data: bytes, password: str) -> str:
    """Decrypt AES-CBC encrypted bytes (IV prepended) and return plaintext."""
    key = derive_key(password)
    iv = data[:16]
    ciphertext = data[16:]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    plaintext = unpad(cipher.decrypt(ciphertext), AES.block_size)
    return plaintext.decode('utf-8')


# ──────────────────────────────────────────────
#  LSB STEGANOGRAPHY — ENCODE / DECODE
# ──────────────────────────────────────────────

DELIMITER = b'$$END$$'   # marks the end of hidden data


def bytes_to_bits(data: bytes):
    """Convert bytes to a list of bits (MSB first)."""
    bits = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    return bits


def bits_to_bytes(bits) -> bytes:
    """Convert a list of bits back to bytes."""
    result = []
    for i in range(0, len(bits), 8):
        byte = 0
        for bit in bits[i:i + 8]:
            byte = (byte << 1) | bit
        result.append(byte)
    return bytes(result)


def encode_image(image: Image.Image, data: bytes) -> Image.Image:
    """
    Hide `data` inside `image` using LSB steganography.
    The data is stored as: data + DELIMITER, with 1 bit per colour channel.
    """
    img = image.convert('RGB')
    pixels = list(img.getdata())

    payload = data + DELIMITER
    bits = bytes_to_bits(payload)

    # Each pixel has 3 channels (R,G,B); we use 1 bit per channel → 3 bits/pixel
    max_bits = len(pixels) * 3
    if len(bits) > max_bits:
        raise ValueError(
            f"Message too large for this image. "
            f"Need {len(bits)} bits, image holds {max_bits} bits."
        )

    new_pixels = []
    bit_idx = 0
    for pixel in pixels:
        new_pixel = list(pixel)
        for channel in range(3):
            if bit_idx < len(bits):
                # Replace LSB of channel with our bit
                new_pixel[channel] = (new_pixel[channel] & ~1) | bits[bit_idx]
                bit_idx += 1
        new_pixels.append(tuple(new_pixel))

    img.putdata(new_pixels)
    return img


def decode_image(image: Image.Image) -> bytes:
    """
    Extract hidden data from an LSB-steganography image.
    Reads bits until DELIMITER is found, then returns the data before it.
    """
    img = image.convert('RGB')
    pixels = list(img.getdata())

    bits = []
    for pixel in pixels:
        for channel in range(3):
            bits.append(pixel[channel] & 1)

    raw = bits_to_bytes(bits)

    delimiter_pos = raw.find(DELIMITER)
    if delimiter_pos == -1:
        raise ValueError("No hidden message found in this image.")
    return raw[:delimiter_pos]


# ──────────────────────────────────────────────
#  ROUTES
# ──────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/encode', methods=['POST'])
def encode():
    try:
        image_file = request.files.get('image')
        message = request.form.get('message', '').strip()
        password = request.form.get('password', '').strip()

        if not image_file or not message or not password:
            return jsonify({'error': 'Image, message, and password are all required.'}), 400

        image = Image.open(image_file.stream)

        # AES-encrypt the message
        encrypted_data = aes_encrypt(message, password)

        # Embed the encrypted bytes into the image via LSB
        stego_image = encode_image(image, encrypted_data)

        # Return the stego image as PNG
        output = io.BytesIO()
        stego_image.save(output, format='PNG')
        output.seek(0)

        return send_file(
            output,
            mimetype='image/png',
            as_attachment=True,
            download_name='stego_image.png'
        )

    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'error': f'Encoding failed: {str(e)}'}), 500


@app.route('/decode', methods=['POST'])
def decode():
    try:
        image_file = request.files.get('image')
        password = request.form.get('password', '').strip()

        if not image_file or not password:
            return jsonify({'error': 'Image and password are both required.'}), 400

        image = Image.open(image_file.stream)

        # Extract encrypted bytes from image
        encrypted_data = decode_image(image)

        # AES-decrypt to get original message
        message = aes_decrypt(encrypted_data, password)

        return jsonify({'message': message})

    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'error': f'Decoding failed — wrong password or image? ({str(e)})'}), 500


if __name__ == '__main__':
    app.run(debug=True)
