#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Package Installer - Installiert Packages aus einer Liste
Autor: Sylvie
Datum: 2026-01-28
 
Package-Installer mit automatischer Verfuegbarkeitspruefung
Installiert nur Packages, die fuer die aktuelle Python-Version verfuegbar sind
 
Verwendung:
    python install_packages.py <pfad_zur_packages.txt>
    python install_packages.py C:\Users\chares\Documents\PythonConfig\packages.txt
    python C:\Users\chares\Documents\PythonConfig\install_packages.py C:\Users\chares\Documents\PythonConfig\packages.txt


    # packages.txt sollte in utf8 gespeichert sein
"""

import subprocess
import sys
from pathlib import Path


def check_package_availability(package_name):
    # Extrahiere Package-Namen (ohne Versionsangabe)
    clean_name = package_name.split('==')[0].split('>=')[0].split('<=')[0].split('~=')[0].strip()
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--dry-run", "--no-deps", package_name],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        error_indicators = [
            "Could not find a version",
            "No matching distribution",
            "ERROR: Invalid requirement"
        ]
        
        if any(indicator in result.stderr for indicator in error_indicators):
            return False
        
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print(f"  Warnung: Timeout bei Pruefung von {package_name}")
        return False
    except Exception as e:
        print(f"  Warnung: Fehler bei Pruefung von {package_name}: {e}")
        return False


def install_package(package_name):
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", package_name],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode == 0:
            if "Requirement already satisfied" in result.stdout:
                return "already_installed"
            return True
        else:
            return False
            
    except subprocess.TimeoutExpired:
        print(f"  Warnung: Timeout bei Installation von {package_name}")
        return False
    except Exception as e:
        print(f"  Warnung: Fehler bei Installation von {package_name}: {e}")
        return False


def main():
    # Pruefe Kommandozeilenargumente
    if len(sys.argv) < 2:
        print("Fehler: Kein Pfad zur packages.txt angegeben")
        print("\nVerwendung:")
        print(f"  python {Path(__file__).name} <pfad_zur_packages.txt>")
        print("\nBeispiel:")
        print(r"  python install_packages.py C:\config\packages.txt")
        sys.exit(1)
    
    packages_file = Path(sys.argv[1])
    
    print(f"Python-Version: {sys.version}")
    print(f"Package-Datei: {packages_file}\n")
    
    # Pruefe, ob Datei existiert
    if not packages_file.exists():
        print(f"Fehler: Datei nicht gefunden: {packages_file}")
        sys.exit(1)
    
    # Lese Packages aus Datei - probiere verschiedene Encodings
    packages = None
    encodings = ['utf-8', 'utf-16', 'utf-16-le', 'utf-16-be', 'cp1252']
    
    for encoding in encodings:
        try:
            with open(packages_file, 'r', encoding=encoding) as f:
                packages = [line.strip() for line in f if line.strip() and not line.strip().startswith('#')]
            print(f"Datei erfolgreich gelesen mit Encoding: {encoding}")
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    
    if packages is None:
        print("Fehler: Konnte Datei mit keinem bekannten Encoding lesen")
        sys.exit(1)
    
    if not packages:
        print("Warnung: Keine Packages in der Datei gefunden")
        sys.exit(0)
    
    print(f"Gefundene Packages: {len(packages)}\n")
    
    # Statistik
    available = []
    unavailable = []
    installed = []
    already_installed = []
    failed = []
    
    # Phase 1: Verfuegbarkeit pruefen
    print("=" * 60)
    print("PHASE 1: Verfuegbarkeit pruefen")
    print("=" * 60)
    
    for package in packages:
        print(f"Pruefe: {package}...", end=" ")
        if check_package_availability(package):
            print("OK - verfuegbar")
            available.append(package)
        else:
            print("NICHT verfuegbar")
            unavailable.append(package)
    
    # Phase 2: Installation
    print("\n" + "=" * 60)
    print("PHASE 2: Installation verfuegbarer Packages")
    print("=" * 60)
    
    for package in available:
        print(f"Installiere: {package}...", end=" ")
        result = install_package(package)
        
        if result == "already_installed":
            print("bereits installiert")
            already_installed.append(package)
        elif result:
            print("erfolgreich")
            installed.append(package)
        else:
            print("fehlgeschlagen")
            failed.append(package)
    
    # Zusammenfassung
    print("\n" + "=" * 60)
    print("ZUSAMMENFASSUNG")
    print("=" * 60)
    print(f"Gesamt:              {len(packages)}")
    print(f"Neu installiert:     {len(installed)}")
    print(f"Bereits vorhanden:   {len(already_installed)}")
    print(f"Nicht verfuegbar:    {len(unavailable)}")
    print(f"Fehlgeschlagen:      {len(failed)}")
    
    if unavailable:
        print(f"\nNicht verfuegbare Packages:")
        for pkg in unavailable:
            print(f"  - {pkg}")
    
    if failed:
        print(f"\nFehlgeschlagene Installationen:")
        for pkg in failed:
            print(f"  - {pkg}")
    
    print("\nInstallation abgeschlossen")


if __name__ == "__main__":
    main()
