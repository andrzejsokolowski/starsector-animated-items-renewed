"""Packs build/frames/<item>.npy into the files the mod ships, see sheet.py.

    python tools/pack.py [item ids...]

The first file holds the game's own icon. The mod compares it with the loaded icon, and leaves the icon
alone when another mod has replaced it.
"""
import os, sys
import numpy as np
from PIL import Image
import sheet
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ICONS='D:/Games/StarSector0985/starsector-core/graphics/icons/cargo/'
ITEMS=dict(alpha_core='ai_core_alpha',gamma_core='ai_core_gamma',beta_core='ai_core_beta',omega_core='ai_omega_core',rare_metals='raremetals',supplies='supplies',fuel='fuel',planetkiller='planetkiller',janus='janus_device',wormhole_anchor='wormhole_anchor',wormhole_scanner='wormhole_scanner',fragment_fabricator='fragment_fabricator',threat_processing_unit='threat_processing_unit',shrouded_substrate='shrouded_substrate',shrouded_thunderhead='shrouded_thunderhead',shrouded_mantle='shrouded_mantle',shrouded_lens='shrouded_lens',heavy_machinery='heavymachinery',organics='organics',organs='organs',drugs='recdrugs',hand_weapons='heavyweapons',lobster='lobster',corrupted_nanoforge='nanoforge_corrupted',pristine_nanoforge='nanoforge_pristine',synchrotron='synchrotron_core',orbital_fusion_lamp='fusion_lamp',coronal_portal='hypershunt_tap',mantle_bore='terraforming_bore',catalytic_core='catalytic_core',soil_nanites='soil_nanites',biofactory_embryo='biofactory_embryo',fullerene_spool='fullerene_spool',plasma_dynamo='plasma_dynamo',cryoarithmetic_engine='cryoarithmetic_engine',drone_replicator='combat_drone_replicator',dealmaker_holosuite='holosuite')
for item,icon in ITEMS.items():
    if sys.argv[1:] and item not in sys.argv[1:]: continue
    a=np.load(f'{ROOT}/build/frames/{item}.npy'); assert a.shape[1:]==(80,80,4)
    sheet.write(f'{ROOT}/graphics/animated_items_renewed/{item}',a,np.asarray(Image.open(ICONS+icon+'.png').convert('RGBA'))); print(item,len(a))
