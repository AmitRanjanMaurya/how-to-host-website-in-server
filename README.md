# 🚀 Website Deployment Guide

<div align="center">

![Dark Theme](https://img.shields.io/badge/Theme-Dark%20Mode-0D1117?style=for-the-badge&logo=github)
![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![ReportLab](https://img.shields.io/badge/ReportLab-PDF-EF4444?style=for-the-badge)
![Matplotlib](https://img.shields.io/badge/Matplotlib-Charts-10B981?style=for-the-badge)

### A comprehensive, production-ready guide for deploying modern web applications

**Apache · Nginx · OpenLiteSpeed | Frontend · Backend · MongoDB**

</div>

---

## 📋 Overview

This repository contains a **professionally designed, dark-themed PDF guide** for deploying full-stack web applications on Linux servers. The PDF is auto-generated using **Python** with `reportlab` and `matplotlib`.

The guide covers everything from initial server setup to SSL configuration and zero-downtime deployments.

---

## 📖 What's Inside the Guide

| # | Section | Description |
|---|---------|------------|
| **Cover** | Title & Overview | Deployment flowchart, server comparison table, performance bar chart |
| **1** | 🖥️ Initial Server Setup | System updates, essential tools, UFW firewall, Node.js 20 (NVM), PM2 |
| **2** | 🔶 Apache | Installation, modules, VirtualHost config, reverse proxy |
| **3** | 🟢 Nginx | Installation, server block, gzip, proxy headers |
| **4** | ⚡ OpenLiteSpeed | Installation, admin panel, vhconf.conf, extprocessor |
| **5** | 🎨 Frontend Deploy | Next.js/React static export, git clone / SCP, permissions |
| **6** | ⚙️ Backend Deploy | Node.js/Express, PM2 cluster mode, ecosystem.config.js |
| **7** | 🍃 MongoDB | MongoDB 7.0, auth users, backup with mongodump, cron jobs |
| **8** | 🔒 SSL (Let's Encrypt) | Certbot for Apache, Nginx & OLS, auto-renewal |
| **9** | 🔄 Future Updates | Zero-downtime frontend/backend updates, DB migration |
| **10** | 🛠️ Troubleshooting | 12 common issues & fixes, 7 pro tips |
| **Last** | 📇 Quick Reference Card | Start/Stop/Restart/Config commands for all 3 servers |

---

## 🎨 Design Highlights

- **Dark theme** — GitHub-style dark background (`#0D1117`)
- **Color-coded sections** — Each section has unique accent colors (Blue, Cyan, Green, Orange, Red, Purple)
- **Professional charts** — Matplotlib-generated flowchart and performance bar chart
- **Styled code blocks** — Green Courier font on dark cards, gray comments
- **Dark tables** — Alternating row colors with colored headers
- **Tip boxes** — Green-accented pro tip callouts
- **Page elements** — Left accent bar, top color bar, footer with page numbers on every page

---

## 🛠️ Prerequisites

- **Python 3.8+**
- Required packages:

```bash
pip install reportlab matplotlib
```

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/AmitRanjanMaurya/how-to-host-website-in-server.git
cd how-to-host-website-in-server
```

### 2. Install dependencies

```bash
pip install reportlab matplotlib
```

### 3. Generate the PDF

```bash
python generate_deployment_guide.py
```

The PDF will be saved as `Website_Deployment_Guide.pdf` in the same directory.

---

## 📁 Project Structure

```
how-to-host-website-in-server/
├── generate_deployment_guide.py   # Main PDF generation script
├── Website_Deployment_Guide.pdf   # Generated PDF output
└── README.md                      # This file
```

---

## 🔧 Customization

You can easily customize the guide by editing `generate_deployment_guide.py`:

| Setting | Variable | Default |
|---------|----------|---------|
| Background color | `BG` | `#0D1117` |
| Card background | `CARD_BG` | `#161B22` |
| Text color | `TEXT_WHITE` | `#E6EDF3` |
| Accent colors | `BLUE`, `CYAN`, `GREEN`, etc. | Various |
| Page size | `A4` | 210 × 297 mm |
| Margins | `LEFT_M`, `RIGHT_M`, `TOP_M`, `BOTTOM_M` | 22, 18, 20, 22 mm |

---

## 📊 Server Performance Comparison

| Server | Requests/Second | Best For |
|--------|:--------------:|----------|
| Apache | 15,000 | Shared hosting, `.htaccess` support |
| Nginx | 25,000 | High traffic, reverse proxy |
| OpenLiteSpeed | 35,000 | Raw speed, cPanel alternative |

---

## 🤝 Contributing

Contributions are welcome! If you'd like to add more sections or improve the guide:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-section`)
3. Commit your changes (`git commit -m "Add new section"`)
4. Push to the branch (`git push origin feature/new-section`)
5. Open a Pull Request

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

## 👤 Author

**Amit Ranjan Maurya**

- GitHub: [@AmitRanjanMaurya](https://github.com/AmitRanjanMaurya)

---

<div align="center">

**⭐ If you found this guide helpful, please give it a star! ⭐**

</div>
