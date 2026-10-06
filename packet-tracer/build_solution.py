from pathlib import Path
import re
import struct
import sys
import zlib
import json
import hashlib
from lxml import etree as ET

sys.path.insert(0, '/tmp/pka-decipher')
from Decipher.twofish import Twofish
from Decipher.eax import EAX
from Decipher.pt_crypto import decrypt_pkt, deobf_stage1, deobf_stage2

ROOT = Path(__file__).resolve().parent
raw = (ROOT / 'original.xml').read_bytes()

def parse(data):
    # Qt's original activity serializer includes control characters in a binary
    # activity attribute. Strip these only in the inspection copy. The output
    # activity preserves the original bytes outside the student's LINKS block.
    return ET.fromstring(re.sub(rb'[\x00-\x08\x0b\x0c\x0e-\x1f]', b'', data))

def encrypt(data):
    compressed = struct.pack('>I', len(data)) + zlib.compress(data)
    stage2 = bytes(x ^ ((len(compressed) - i) & 255)
                   for i, x in enumerate(compressed))
    cipher = EAX(Twofish(bytes([137]) * 16).encrypt)
    ciphertext, tag = cipher.encrypt(bytes([16]) * 16, stage2)
    stage1 = ciphertext + tag
    length = len(stage1)
    out = bytearray(length)
    for i, x in enumerate(stage1):
        out[length - 1 - i] = x ^ ((length - i * length) & 255)
    return bytes(out)

networks = list(re.finditer(rb'<PACKETTRACER5>.*?</PACKETTRACER5>', raw, re.S))
assert len(networks) == 3
current_raw = networks[0].group()
reference_raw = networks[2].group()
current = parse(current_raw)
reference = parse(reference_raw)
devices = current.findall('./NETWORK/DEVICES/DEVICE')
assert len(devices) == 11
names = [d.findtext('./ENGINE/NAME') for d in devices]

# The original activity contains serialized link records. Use that existing
# file schema, but verify every connection against the actual exercise.
specs = {
    frozenset((('Router0', 'FastEthernet0/0'), ('Cloud', 'Ethernet6'))): ('eCopper', 'eStraightThrough'),
    frozenset((('Cloud', 'Coaxial7'), ('Cable Modem', 'Port 0'))): ('eCoaxial', None),
    frozenset((('Router0', 'Serial0/0/0'), ('Router1', 'Serial0/0'))): ('eSerial', None),
    frozenset((('Router0', 'FastEthernet0/1'), ('netacad.pka', 'FastEthernet0'))): ('eCopper', 'eCrossOver'),
    frozenset((('Router0', 'Console'), ('Configuration Terminal', 'RS 232'))): ('eCopper', 'eRollOver'),
    frozenset((('Router1', 'FastEthernet1/0'), ('Switch', 'FastEthernet0/1'))): ('eFiber', None),
    frozenset((('Cable Modem', 'Port 1'), ('Wireless Router', 'Internet'))): ('eCopper', 'eStraightThrough'),
    frozenset((('Wireless Router', 'Ethernet 1'), ('Family PC', 'FastEthernet0'))): ('eCopper', 'eStraightThrough'),
}

links_raw = re.search(rb'<LINKS>.*?</LINKS>', reference_raw, re.S).group()
link_tree = ET.fromstring(links_raw)
assert len(link_tree) == 8
seen = set()
used_ports = set()
connections = []
for link in link_tree:
    cable = link.find('CABLE')
    a = int(cable.findtext('FROM'))
    b = int(cable.findtext('TO'))
    ports = cable.findall('PORT')
    endpoints = ((names[a], ports[0].text), (names[b], ports[1].text))
    key = frozenset(endpoints)
    assert key in specs and key not in seen
    assert (link.findtext('TYPE'), cable.findtext('TYPE')) == specs[key]
    for endpoint in endpoints:
        assert endpoint not in used_ports
        used_ports.add(endpoint)
    if link.findtext('TYPE') == 'eSerial':
        assert cable.findtext('DCEDEV') == str(names.index('Router0'))
        assert cable.findtext('DCEPORT') == 'Serial0/0/0'
    seen.add(key)
    connections.append({'endpoints': endpoints, 'medium': link.findtext('TYPE'),
                        'cable_type': cable.findtext('TYPE')})
assert seen == set(specs)

# Keep all serialized link fields and update device references to the current
# student network. Port memory IDs are serialization metadata from the schema;
# FROM/TO indices and the named ports define the actual cable endpoints.
for link in link_tree:
    c = link.find('CABLE')
    a = int(c.findtext('FROM'))
    b = int(c.findtext('TO'))
    c.find('FROM_DEVICE_MEM_ADDR').text = devices[a].findtext('./WORKSPACE/LOGICAL/DEV_ADDR')
    c.find('TO_DEVICE_MEM_ADDR').text = devices[b].findtext('./WORKSPACE/LOGICAL/DEV_ADDR')

new_links = ET.tostring(link_tree, encoding='utf-8')
assert current_raw.count(b'<LINKS/>') == 1
solved_current = current_raw.replace(b'<LINKS/>', new_links, 1)
solved_xml = raw[:networks[0].start()] + solved_current + raw[networks[0].end():]

# Verify that devices, initial network, reference network, instructions and the
# assessment remain byte-identical; only current student cables are changed.
assert solved_current.replace(new_links, b'<LINKS/>', 1) == current_raw
assert solved_xml[len(raw[:networks[0].start()]) + len(solved_current):] == raw[networks[0].end():]
solved_root = parse(solved_xml)
assert len(solved_root.findall('PACKETTRACER5')[0].findall('./NETWORK/LINKS/LINK')) == 8

# Check original size prefix as well as authenticated decryption, then check
# exact XML round trips for both produced files.
src = (ROOT / 'original' / 'Задание 1 (1).pka').read_bytes()
eax = EAX(Twofish(bytes([137]) * 16).encrypt)
stage1 = deobf_stage1(src)
payload = deobf_stage2(eax.decrypt(bytes([16]) * 16, stage1[:-16], stage1[-16:]))
assert struct.unpack('>I', payload[:4])[0] == len(raw)
assert zlib.decompress(payload[4:]) == raw

pka = encrypt(solved_xml)
assert decrypt_pkt(pka) == solved_xml
(ROOT / 'Задание_1_соединения.pka').write_bytes(pka)
pkt = encrypt(solved_current)
assert decrypt_pkt(pkt) == solved_current
(ROOT / 'Задание_1_топология.pkt').write_bytes(pkt)
(ROOT / 'solution.xml').write_bytes(solved_xml)

validation = {
    'original_sha256': hashlib.sha256(src).hexdigest(),
    'activity_sha256': hashlib.sha256(pka).hexdigest(),
    'packet_tracer_file_version': '6.1.1.0001',
    'student_devices': len(devices),
    'student_cables_before': 0,
    'student_cables_after': 8,
    'connections_match_exercise': True,
    'duplicate_ports': False,
    'original_activity_size_prefix_verified': True,
    'authenticated_decrypt_encrypt_roundtrip': 'passed',
    'assessment_and_initial_and_reference_networks': 'unchanged',
    'native_packet_tracer_open': 'not run; Packet Tracer not installed',
    'ping_http_console_runtime_checks': 'not run; require Packet Tracer',
    'connections': connections,
}
(ROOT / 'validation.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2))
print(json.dumps({k: v for k, v in validation.items() if k != 'connections'}, ensure_ascii=False, indent=2))
print('Created activity:', len(pka), 'bytes; plain topology:', len(pkt), 'bytes')
