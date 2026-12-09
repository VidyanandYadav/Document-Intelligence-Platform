import sys, os
sys.path.insert(0, r'C:\Projects\ekis\backend')
os.chdir(r'C:\Projects\ekis')
from app.db.database import Base, engine
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from app.models.document import Document, DocumentChunk
from app.models.conversation import Conversation, Message
print('Tables discovered:')
for table in Base.metadata.sorted_tables:
    print(f'  {table.name}')
print('All models OK.')
