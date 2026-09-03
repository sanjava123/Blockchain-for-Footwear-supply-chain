# FootChain — Blockchain in Footwear Supply Chains Using PoA and XAI

## Overview

FootChain is a self-hosted, permissioned blockchain system designed to improve **traceability, authentication, and counterfeit detection in footwear supply chains**.

The system combines **Proof of Authority (PoA)** blockchain, cryptographic product identities, dual QR-code authentication, MongoDB, anomaly detection, and Explainable AI (XAI).

## Key Features

- Three-node **Proof of Authority (PoA)** blockchain
- **ECDSA-SECP256k1** digital signatures for individual footwear units
- **SHA-256** hashing and Merkle-tree-based block structure
- Dual QR codes for every product:
  - **Private QR:** AES-128-CBC encrypted and restricted to authorized roles
  - **Public QR:** Customer-facing authenticity verification
- **MongoDB** for product, event, batch, and QR-code data
- Excel-based batch product registration
- Role-based supply-chain updates
- Duplicate-scan detection
- **EDBN-LGOA** anomaly detection
- **SHAP-based XAI** for explaining anomaly predictions
- Digital authenticity and traceability certificates

## Supply Chain Roles

The system supports five entities:

- Manufacturer
- Warehouse Management
- Delivery Service Provider
- Retailer
- Consumer

Authorized supply-chain participants can update product events according to their assigned roles, while consumers can verify products using the public QR code.

## System Workflow

```text
Excel Manifest
      ↓
Generate Unique Product IDs
      ↓
ECDSA Digital Signing
      ↓
Generate Dual QR Codes
      ↓
Supply Chain Events
      ↓
PoA Validator Nodes
      ↓
SHA-256 + Merkle Tree
      ↓
Blockchain + MongoDB
      ↓
EDBN-LGOA Anomaly Detection
      ↓
SHAP XAI Explanation
      ↓
Authenticity & Traceability Certificate
