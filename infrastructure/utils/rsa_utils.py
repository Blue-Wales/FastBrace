#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : rsa_utils.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import base64

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
from loguru import logger

from infrastructure.core.error_handler import InvalidInputError
from infrastructure.core.settings import app_settings


class RSAUtils:
    """RSA encryption and decryption utility class."""

    @staticmethod
    def generate_key_pair(key_size: int = 2048) -> tuple[str, str]:
        """Generate an RSA key pair.

        :param key_size: Key length in bits, default 2048
        :return: Tuple of (private_key_pem, public_key_pem)
        """
        try:
            # Generate private key
            private_key = rsa.generate_private_key(
                public_exponent=65537, key_size=key_size, backend=default_backend()
            )

            # Serialize private key
            private_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            ).decode("utf-8")

            # Derive and serialize public key
            public_key = private_key.public_key()
            public_pem = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            ).decode("utf-8")

            return private_pem, public_pem

        except Exception as e:
            logger.error(f"生成RSA密钥对失败: {e}")
            raise

    @staticmethod
    def encrypt_with_public_key(data: str, public_key_pem: str) -> str:
        """Encrypt plaintext data using an RSA public key.

        :param data: Plaintext string to encrypt
        :param public_key_pem: PEM-encoded public key
        :return: Base64-encoded ciphertext
        """
        try:
            # Load public key
            public_key = serialization.load_pem_public_key(
                public_key_pem.encode("utf-8"), backend=default_backend()
            )

            # Ensure key is an RSA public key
            if not isinstance(public_key, RSAPublicKey):
                raise ValueError("提供的公钥不是RSA类型")

            # Encrypt data
            encrypted_data = public_key.encrypt(
                data.encode("utf-8"),
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None,
                ),
            )

            # Base64-encode ciphertext
            return base64.b64encode(encrypted_data).decode("utf-8")

        except Exception as e:
            logger.error(f"RSA公钥加密失败: {e}")
            raise

    @staticmethod
    def decrypt_with_private_key(encrypted_data: str, private_key_pem: str) -> str:
        """Decrypt Base64-encoded ciphertext using an RSA private key.

        :param encrypted_data: Base64-encoded ciphertext
        :param private_key_pem: PEM-encoded private key
        :return: Decrypted plaintext string
        """
        try:
            # Load private key
            private_key = serialization.load_pem_private_key(
                private_key_pem.encode("utf-8"),
                password=None,
                backend=default_backend(),
            )

            # Ensure key is an RSA private key
            if not isinstance(private_key, RSAPrivateKey):
                raise ValueError("提供的私钥不是RSA类型")

            # Base64-decode ciphertext
            encrypted_bytes = base64.b64decode(encrypted_data.encode("utf-8"))

            # Decrypt data
            decrypted_data = private_key.decrypt(
                encrypted_bytes,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None,
                ),
            )

            return decrypted_data.decode("utf-8")

        except Exception as e:
            logger.warning(f"RSA私钥解密失败: {e}")
            raise

    @staticmethod
    def get_public_key_fingerprint(public_key_pem: str) -> str:
        """Compute the public key fingerprint for verification.

        :param public_key_pem: PEM-encoded public key
        :return: Hex string of the first 16 bytes of the SHA-256 digest
        """
        try:
            # Load public key
            public_key = serialization.load_pem_public_key(
                public_key_pem.encode("utf-8"), backend=default_backend()
            )

            # Ensure key is an RSA public key
            if not isinstance(public_key, RSAPublicKey):
                raise ValueError("提供的公钥不是RSA类型")

            # Export DER-encoded public key
            public_key_der = public_key.public_bytes(
                encoding=serialization.Encoding.DER,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )

            # Compute SHA-256 digest
            digest = hashes.Hash(hashes.SHA256(), backend=default_backend())
            digest.update(public_key_der)
            fingerprint = digest.finalize()

            # Return hex representation of the first 16 bytes
            return fingerprint[:16].hex()

        except Exception as e:
            logger.error(f"获取公钥指纹失败: {e}")
            raise


class RSAPasswordEncryption:
    """RSA password encryption manager."""

    def __init__(self, private_key_pem: str):
        """Initialize the RSA password encryption manager.

        :param private_key_pem: Server-side PEM-encoded private key
        """
        self.private_key_pem = private_key_pem
        self.rsa_utils = RSAUtils()

    def decrypt_password(self, encrypted_password: str) -> str:
        """Decrypt an encrypted password submitted by the frontend.

        :param encrypted_password: RSA-encrypted password from the frontend
        :return: Decrypted plaintext password
        """
        return self.rsa_utils.decrypt_with_private_key(encrypted_password, self.private_key_pem)

    def get_public_key_for_frontend(self) -> dict[str, str]:
        """Return public key details required by the frontend.

        :return: Dictionary containing public key PEM, fingerprint, and algorithm
        """
        # Extract public key from private key
        private_key = serialization.load_pem_private_key(
            self.private_key_pem.encode("utf-8"),
            password=None,
            backend=default_backend(),
        )

        # Ensure key is an RSA private key
        if not isinstance(private_key, RSAPrivateKey):
            raise ValueError("提供的私钥不是RSA类型")

        public_key = private_key.public_key()
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")

        fingerprint = self.rsa_utils.get_public_key_fingerprint(public_pem)

        return {
            "public_key": public_pem,
            "fingerprint": fingerprint,
            "algorithm": "RSA-OAEP-SHA256",
        }


def rsa_password_validator(value: str) -> str:
    """Validate and optionally RSA-decrypt a password value."""
    if not isinstance(value, str):
        raise ValueError("密码必须是字符串类型")

    # Return directly if RSA encryption is disabled
    if not app_settings.rsa.enabled:
        return value

    try:
        # Attempt RSA decryption
        rsa_manager = RSAPasswordEncryption(app_settings.rsa.private_key)
        return rsa_manager.decrypt_password(value)
    except Exception as e:
        logger.debug(f"密码解密失败: {e}")
        raise InvalidInputError("密码解密失败")
