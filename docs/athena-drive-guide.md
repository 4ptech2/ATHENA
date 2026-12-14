# ATHENA drive setup for the new PC

Use this kit on the PC with the 300 GB allocation. It prepares storage and archives two approved releases. It does not install software, run the packages, download files, change Windows settings or enable drive saving automatically.

## Before you start

Ask IT to confirm the drive letter and backup arrangements. Keep at least 30 GB free. Use a new folder such as `D:\ATHENA` only on the designated new drive. Never choose the development folder on the current PC. An existing initialized ATHENA storage folder is safe to reuse.

Have IT stage approved releases in a separate local folder outside Git, for example as follows. Both supplied checksum files must come from the trusted release. Never generate replacement checksums for a package that failed verification.

```text
C:\Approved ATHENA\
  kronos-v0.5\
    ATHENA.exe
    ATHENA.exe.sha256.txt
  kronos-offline-v7\
    ATHENA-Offline-v7-DD-MM-YYYY.zip
    ATHENA-Offline-v7-DD-MM-YYYY.zip.sha256.txt
```

The versions are examples. Keep the real date and release filenames. Use one subfolder per release tag. The kit chooses the highest numeric version of each app in this folder. A missing or damaged newest package stops setup. Checksums detect changes, so IT must also check where the files came from.

## Run the kit

1. Keep the kit together. Its root contains ATHENA-Drive-Setup.bat and the compiler folder with athena_setup.py, athena_drive.py and errcodes.py.
2. Double-click **ATHENA-Drive-Setup.bat**. Enter the full storage path and then the approved release folder. Do not use network shares, shortcuts, linked folders or a Git checkout for either path.
3. Look for **Ready** and two verified packages. Open the newest text report in the reports folder. Check integrity, privacy, reserve and budget. The matching CSV opens in Excel. Ask IT about any warning above 80%.
4. Run the kit again with the same folders. Expect zero new copies and a separate numbered report. The apps folder keeps each release and its SHA256SUMS. Previous versions stay available.
5. Have IT confirm a successful backup and restore test. Drive saving needs a compatible app build and ATHENA_DRIVE set to the initialized folder when launching it. Archived releases may predate that feature.

If setup stops, check both paths, the two release tags, package names, original checksums and free space. Keep any partial copies for IT to inspect. Setup never replaces an existing version. Do not delete records or bypass a failed check. For monthly reports, IT can run `python compiler\vclc.py drive report "D:\ATHENA"` from the full toolchain with the confirmed path.

## Message for IT

Please confirm the new PC has a dedicated local 300 GB allocation, its drive letter and the GPU model. Please provide Python 3.11 or later on PATH as python, Git, the approved GPU driver and a matching pinned PyTorch build for training. Only Python is needed to run this kit. Please obtain approval before downloads or installation. Stage the approved desktop and Offline releases and their original checksums as above.

Restrict access to Boss for the pilot. Include work, models and reports under the ATHENA root in the company backup on separate storage. Confirm the backup schedule and test recovery with invented files. Copies on the same drive cannot protect against disk failure. Keep company data and trained models private.
