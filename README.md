# face-recognition-vFinal

Step 1: download anaconda

Step 2: open anaconda prompt

Step 3: go to the properties of anaconda prompt. In start In box put te directory of the project folder.

Step 4: create virtual environment
conda create -n <env_name>

Step 5:activate environment
conda activate <env_name>

Step 6: install packages
   * conda install -c anaconda django
   * conda install -c anaconda cmake
   * pip install opencv-python
   * conda install -c conda-forge face_recognition
   * pip install opencv-contrib-python
   * pip install mysqlclient
   * pip install django-crispy-forms
   * pip install django-filter

Step 7: run Django
python manage.py runserver
