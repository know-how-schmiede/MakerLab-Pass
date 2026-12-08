"""Preview or configure exactly one USB CCID device for one Proxmox LXC."""
import argparse
from datetime import datetime, timezone
import os
import json
from pathlib import Path
import re
import stat
import subprocess
import time


def command(*args):
    return subprocess.check_output(args,text=True,stderr=subprocess.STDOUT).strip()


def usb_identity(device,expected,sysfs=Path('/sys')):
    resolved=Path(device).resolve(strict=True)
    if not re.fullmatch(r'/dev/bus/usb/[0-9]{3}/[0-9]{3}',str(resolved)):
        raise ValueError('Nur einen konkreten USB-Geraeteknoten unter /dev/bus/usb angeben.')
    info=resolved.stat()
    if not stat.S_ISCHR(info.st_mode):
        raise ValueError('USB-Ziel ist kein Zeichengeraet.')
    node=(sysfs/'dev'/'char'/f'{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}').resolve(strict=True)
    vendor=(node/'idVendor').read_text().strip().lower()
    product=(node/'idProduct').read_text().strip().lower()
    if f'{vendor}:{product}'!=expected.lower():
        raise ValueError('Hardware-ID stimmt nicht mit der freigegebenen Auswahl ueberein.')
    if not re.fullmatch(r'[0-9]+-[0-9]+(?:\.[0-9]+)*',node.name):
        raise ValueError('Keine einzelne USB-Portadresse erkannt; Hub-/Controllerfreigabe abgewiesen.')
    serial=(node/'serial').read_text().strip() if (node/'serial').is_file() else ''
    selector=f'KERNEL=="{node.name}"'
    if re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}',serial):
        selector+=f', ATTR{{serial}}=="{serial}"'
    return {'node':str(resolved),'vendor':vendor,'product':product,'kernel':node.name,'selector':selector}


def binding_plan(ctid,slot,gid,identity,config,previous=None):
    if not 100<=ctid<=999999999 or not 0<=slot<=63 or not 0<=gid<=2147483647:
        raise ValueError('Container-ID, Geraeteslot oder Gruppen-ID ungueltig.')
    alias=f'/dev/makerlab-nfc-{ctid}'
    # libusb opens the canonical bus/device path; passing only an alias would
    # create the wrong path inside the LXC even though the device node exists.
    value=f'path={identity["node"]},uid=0,gid={gid},mode=0660'
    existing=re.search(rf'^dev{slot}:\s*(.+)$',config,re.M)
    allowed={identity['node'],'path='+identity['node']}
    if previous and all(previous.get(field)==identity.get(field) for field in ('vendor','product','kernel')) and previous.get('slot')==slot:
        allowed.update((previous['node'],'path='+previous['node']))
    if existing and existing[1].split(',')[0] not in allowed:
        raise ValueError(f'dev{slot} ist bereits anderweitig belegt; freien Slot explizit waehlen.')
    if any(re.match(r'\s*lxc\.(mount\.entry|cgroup2?\.devices\.allow).*189:',line) for line in config.splitlines()):
        raise ValueError('Vorhandene manuelle USB-Freigaben zuerst pruefen; keine parallele Breitfreigabe anlegen.')
    rule=(f'SUBSYSTEM=="usb", ENV{{DEVTYPE}}=="usb_device", ATTR{{idVendor}}=="{identity["vendor"]}", '
          f'ATTR{{idProduct}}=="{identity["product"]}", {identity["selector"]}, SYMLINK+="makerlab-nfc-{ctid}"\n')
    return {'alias':alias,'value':value,'rule':rule,'slot':f'dev{slot}','ctid':ctid}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ctid',type=int,required=True)
    parser.add_argument('--device',required=True)
    parser.add_argument('--usb-id',required=True)
    parser.add_argument('--slot',type=int,default=0)
    parser.add_argument('--device-gid',type=int)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args(argv)
    if not re.fullmatch(r'[0-9a-fA-F]{4}:[0-9a-fA-F]{4}',args.usb_id):
        raise ValueError('USB-ID als vierstellige Vendor:Product-Hexwerte angeben.')
    identity=usb_identity(args.device,args.usb_id)
    config=command('pct','config',str(args.ctid))
    running=command('pct','status',str(args.ctid))=='status: running'
    state_path=Path(f'/etc/makerlab-pass-nfc/{args.ctid}.json')
    if state_path.is_symlink():
        raise ValueError('Symbolische lokale Zuordnungsdatei abgewiesen.')
    previous=json.loads(state_path.read_text()) if state_path.is_file() else None
    gid=args.device_gid
    if gid is None:
        if not running:
            if not previous or not all(previous.get(field)==identity.get(field) for field in ('vendor','product','kernel')):
                raise ValueError('--device-gid aus der Vorschau am laufenden Container angeben.')
            gid=previous['gid']
        else:
            gid=int(command('pct','exec',str(args.ctid),'--','python3','-c',
                "import grp; names={g.gr_name:g.gr_gid for g in grp.getgrall()}; print(names.get('pcscd',0))"))
    plan=binding_plan(args.ctid,args.slot,gid,identity,config,previous)
    print(f'Proxmox: {command("pveversion")}\nContainer: {args.ctid}; USB-ID: {args.usb_id}; aktueller Knoten: {identity["node"]}')
    print(f'Stabile Auswahl: {identity["selector"]}\n{plan["slot"]}: {plan["value"]}\nGruppen-ID im Container: {gid}')
    print('Nur dieses Geraet; keine Freigabe des USB-Verzeichnisses oder aller 189:* Geraete.')
    if not args.apply:
        print(f'Vorschau; keine Aenderung. Vor --apply Container stoppen und --device-gid {gid} mitgeben.')
        return
    if os.geteuid()!=0 or running:
        raise ValueError('Anwendung nur als Proxmox-root bei gestopptem Zielcontainer. Es wird nicht automatisch gestoppt.')
    rule_path=Path(f'/etc/udev/rules.d/99-makerlab-nfc-{args.ctid}.rules')
    if rule_path.is_symlink() or (rule_path.exists() and 'makerlab-nfc-' not in rule_path.read_text()):
        raise ValueError('Unerwartetes bestehendes Regelziel; keine Aenderung.')
    if input('Diesen konkreten Reader an diesen Container binden? JA/nein: ')!='JA':
        print('Abgebrochen; keine Aenderung.')
        return
    backup=Path('/var/backups/makerlab-pass-nfc')/f'{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{args.ctid}-{os.getpid()}'
    backup.mkdir(parents=True,mode=0o700)
    (backup/'container.conf').write_text(config+'\n')
    previous=rule_path.read_bytes() if rule_path.exists() else None
    if previous is not None:
        (backup/'udev.rules').write_bytes(previous)
    try:
        rule_path.write_text(plan['rule']);rule_path.chmod(0o644)
        command('udevadm','control','--reload-rules')
        command('udevadm','trigger','--action=add','--subsystem-match=usb','--sysname-match='+identity['kernel'])
        for _ in range(20):
            if Path(plan['alias']).resolve()==Path(identity['node']):
                break
            time.sleep(0.1)
        else:
            raise ValueError('Stabile Geraetezuordnung nicht entstanden; Container unveraendert.')
        # Recheck the target slot immediately before the single atomic pct change.
        binding_plan(args.ctid,args.slot,gid,identity,command('pct','config',str(args.ctid)),previous)
        command('pct','set',str(args.ctid),'--'+plan['slot'],plan['value'])
    except Exception:
        if previous is None:
            rule_path.unlink(missing_ok=True)
        else:
            rule_path.write_bytes(previous)
        command('udevadm','control','--reload-rules')
        raise
    state_path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    state_path.write_text(json.dumps({**identity,'slot':args.slot,'gid':gid})+'\n')
    state_path.chmod(0o600)
    print(f'Geraet zugeordnet; Sicherung: {backup}. Container jetzt starten und PC/SC darin pruefen.')
    print('Nach Wiederanschluss/USB-Nummernwechsel diese Zuordnung mit aktuellem Knoten bei gestopptem Container erneuern, dann starten.')


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,subprocess.CalledProcessError) as error:
        raise SystemExit(f'USB-Einrichtung nicht abgeschlossen: {error}') from None
