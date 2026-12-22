"""Transactional, selected-ID update of a previously verified building archive.

The master scene, ordinary full export and pack.mjs inputs keep their original
formats. The caller must check the non-selected city geometry separately.
"""
from copy import copy
import csv
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
from zipfile import ZipFile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def selection(root):
    if '--' not in sys.argv:
        return None
    args=sys.argv[sys.argv.index('--')+1:]
    require(len(args)>=4 and args[0]=='--stage' and args[2]=='--only',
            'Use node apps/blender/blender.mjs buildings --only B_123 B_456')
    return Patch(root,Path(args[1]),args[3:])


def catalog(data):
    table=csv.reader(io.StringIO(data.decode('utf-8-sig'),newline=''))
    header=next(table)
    require(header[0]=='지도 ID' and header[7]=='개별 원본','Unknown 목록.csv layout')
    rows={}
    for row in table:
        require(len(row)==len(header),'Incomplete 목록.csv row')
        key,name=row[0],row[7]
        require(re.fullmatch('B_[0-9]+',key) and key not in rows,'Invalid building ID: '+key)
        if name:
            require(name.startswith(key+' ') and name.endswith('.blend') and
                    '/' not in name and '\\' not in name,'Invalid file: '+name)
        rows[key]=row
    return header,rows


def texture_names(dependencies,keys):
    require(isinstance(dependencies,dict) and set(dependencies)==keys,'Invalid textures.json IDs')
    names=set()
    for key,files in dependencies.items():
        require(isinstance(files,list),'Invalid texture list: '+key)
        for filename in files:
            require(isinstance(filename,str) and filename not in ('','.','..') and
                    '/' not in filename and '\\' not in filename,'Invalid texture: '+repr(filename))
            names.add('pbr/'+filename)
    return names


class Patch:
    def __init__(self,root,stage,ids):
        self.live=(root/'generated').resolve()
        self.stage=stage.resolve()
        require(self.stage.parent==self.live and self.stage.name.startswith('.buildings-')
                and self.stage.is_dir(),'Invalid staging directory')
        self.ids=set(ids)
        require(self.ids and len(self.ids)==len(ids) and all(re.fullmatch('B_[0-9]+',k) for k in ids),
                'Missing or duplicate building ID')
        self.assets=root.parents[1]/'packages/assets'
        self.archive=self.assets/'Gwacheon-buildings.zip'
        self.index=self.live/'buildings/목록.csv'
        self.new_index=self.stage/'buildings/목록.csv'
        self.candidate=self.stage/self.archive.name
        self.prior=self.archive.stat()
        self.old_csv=self.index.read_bytes()
        self.header,self.rows=catalog(self.old_csv)
        self.names={k:r[7] for k,r in self.rows.items() if r[7]}
        require(self.ids<=self.names.keys(),'Not editable in previous archive: '+str(self.ids-self.names.keys()))
        with ZipFile(self.archive) as old:
            require(old.read('목록.csv')==self.old_csv,'Previous ZIP and generated/buildings/목록.csv disagree')

    def check_catalog(self):
        header,rows=catalog(self.new_index.read_bytes())
        require(header==self.header and rows.keys()==self.rows.keys(),'Changed building inventory. Run a full export.')
        for k,row in rows.items():
            require(self.rows[k][7]==row[7],'Changed filename or height coverage: '+k)
            require(k in self.ids or self.rows[k]==row,'Changed metadata outside --only: '+k)
        return rows

    def publish(self,changed,verify):
        """Reopen all ZIP entries. Reopen selected extracted scenes in Blender."""
        require(set(changed)==self.ids,'Missing selected dependencies')
        rows=self.check_catalog()
        old_files={'목록.csv','textures.json',*self.names.values()}
        target={self.names[k] for k in self.ids}
        with ZipFile(self.archive) as old:
            deps=json.loads(old.read('textures.json'))
            textures=texture_names(deps,self.names.keys())
            old_files.update(textures)
            require(len(old.namelist())==len(old_files) and set(old.namelist())==old_files,
                    'Incomplete or duplicate previous ZIP members')
            deps.update(changed)
            require(texture_names(deps,self.names.keys())==textures,
                    'Shared texture set changed. Run a full export.')
            new_data={'목록.csv':self.new_index.read_bytes(),
                      'textures.json':json.dumps(deps,sort_keys=True).encode()}
            # A non-target file must come from the same prior package as the
            # index. Keep timestamps and permissions for every untouched member.
            for directory in ('buildings','editable'):
                files=self.live/directory
                require(sum(1 for p in files.glob('*.blend'))==len(self.names),
                        'Unexpected .blend file count in '+str(files))
                for name in self.names.values():
                    require((files/name).is_file(),'Missing file: '+str(files/name))
            with ZipFile(self.candidate,'x') as new:
                for info in old.infolist():
                    name=info.filename
                    data=old.read(info)
                    if name in textures:
                        require(data==(self.assets/name).read_bytes(),'Changed PBR file: '+name)
                    elif name not in new_data:
                        require(data==(self.live/'editable'/name).read_bytes(),'Local edit differs from ZIP: '+name)
                    if name in target:
                        new.write(self.stage/'editable'/name,name)
                    else:
                        new.writestr(copy(info),new_data.get(name,data))
            check=self.stage/'check'
            with ZipFile(self.candidate) as new:
                require(new.namelist()==old.namelist(),'ZIP inventory changed')
                for name in new.namelist():
                    if name in target:
                        expected=(self.stage/'editable'/name).read_bytes()
                    elif name in new_data:
                        expected=new_data[name]
                    else:
                        expected=old.read(name)
                    require(new.read(name)==expected,'ZIP verification failed: '+name)
                    if name in target or name in textures:
                        new.extract(name,check)
            for k in sorted(self.ids):
                verify(check/self.names[k],rows[k],deps[k])
        self.commit()

    def commit(self):
        # Replace the ZIP last. Keep recoverable copies of every local file
        # until this final atomic rename succeeds, even on a full disk.
        now=self.archive.stat()
        require(os.path.samestat(now,self.prior) and now.st_mtime_ns==self.prior.st_mtime_ns
                and now.st_size==self.prior.st_size and self.index.read_bytes()==self.old_csv,
                'Building archive changed during export')
        changes=[Path(folder)/self.names[k] for folder in ('buildings','editable') for k in sorted(self.ids)]
        changes.append(Path('buildings/목록.csv'))
        backups=self.stage/'previous'
        backups.mkdir()
        replaced=[]
        try:
            for i,relative in enumerate(changes):
                path=self.live/relative
                backup=backups/str(i)
                shutil.copy2(path,backup)
                os.replace(self.stage/relative,path)
                replaced.append((path,backup))
            os.replace(self.candidate,self.archive)
        except BaseException:
            for path,backup in reversed(replaced):
                os.replace(backup,path)
            raise
