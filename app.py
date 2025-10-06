from flask import Flask,flash,request,render_template,redirect,url_for,session,send_file
from otp import genotp 
from cmail import send_mail
from stoken import entoken,dntoken
import mysql.connector
from io import BytesIO
from mysql.connector import(connection)
mydb=mysql.connector.connect(user='root',host='localhost',password='root',db='snmprj')
app=Flask(__name__)
app.secret_key='code@123'
@app.route('/') # base route
def home():
    return render_template('welcome.html')
@app.route('/userregister',methods=['GET','POST'])
def userregister():
    if request.method=='POST':
        print(request.form)
        username=request.form['username']
        useremail=request.form['email']
        password=request.form['password']
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select count(useremail) from users where useremail=%s',[useremail])
        email_count=cursor.fetchone()
        if email_count[0]==0:
            gotp=genotp()
            userdata={'useremail':useremail,'username':username,'password':password,'gotp':gotp}
            subject='OTP for SNM Application'
            body=f'Use the given OTP {gotp}'
            send_mail(to=useremail,body=body,subject=subject)
            flash(f'OTP has been sent to {useremail}')
            return redirect(url_for('otpverify',endata=entoken(data=userdata)))
        elif email_count[0]==1:
            flash(f'{useremail} already existed please login')
            return redirect(url_for('userregister'))
        else:
            flash('Oops')
    return render_template('register.html')

@app.route('/otpverify/<endata>',methods=['GET','POST'])
def otpverify(endata):
    if request.method=='POST':
        user_otp=request.form['otp']
        dndata=dntoken(data=endata)
        if dndata['gotp']==user_otp:
            cursor=mydb.cursor()
            cursor.execute('insert into users(username,useremail,password) values(%s,%s,%s)',[dndata['username'],dndata['useremail'],dndata['password']])
            mydb.commit()
            cursor.close()
            flash(f'Details registered successfully')
            return redirect(url_for('userlogin'))
        else:
            flash('Invalid OTP')
    return render_template('otp.html')

@app.route('/userlogin',methods=['GET','POST'])
def userlogin():
    if not session.get('user'):
        if request.method=='POST':
            login_usermail=request.form['email']
            login_password=request.form['password']
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where useremail=%s',[login_usermail])
            email_count=cursor.fetchone()
            if email_count[0]==1:
                cursor.execute('select password from users where useremail=%s',[login_usermail])
                stored_password=cursor.fetchone()
                if stored_password[0]==login_password:
                    session['user']=login_usermail
                    return redirect(url_for('dashboard'))
                else:
                    flash('password was incorrect')
                    return redirect(url_for('userlogin'))
            elif email_count[0]==0:
                flash(f'{login_usermail} not found')
                return redirect(url_for('userlogin'))
        return render_template('login.html')
    else:
        return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    if session.get('user'):
        return render_template('dashboard.html')
    else:
        flash('please login first')
        return redirect(url_for('userlogin'))

@app.route('/addnotes',methods=['POST'])
def addnotes():
    if session.get('user'):
        if request.method=='POST':
            title=request.form['note-title']
            description=request.form['note-description']
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s', [session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('insert into notes(Title, Description, added_by) values(%s,%s,%s)', [title, description, user_id[0]])
                mydb.commit()
                flash('notes add successfully')
                return redirect(url_for('dashboard'))
            else:
                flash('user id not found')
                return redirect(url_for('addnotes'))
        else:
            flash('could not store data')
            return redirect(url_for('dashboard'))
    else:
        flash('please login first to add notes')
        return redirect(url_for('userlogin'))

@app.route('/viewallnotes')
def viewallnotes():
    if session.get('user'):
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select * from notes where added_by=(select userid from users where useremail=%s)', [session.get('user')])
        all_notesdata=cursor.fetchall()
        if all_notesdata:
            return render_template('dashboard.html', all_notesdata=all_notesdata)
        else:
            flash('Could not fetch notes data')
            return redirect(url_for('dashboard'))
    else:
        flash ('please login to view all notes')
        return redirect(url_for('dashboard'))
@app.route('/viewnotes/<nid>')
def viewnotes(nid):
    if session.get('user'):
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select *from notes where nid=%s',[nid])
        notes_data=cursor.fetchone()
        if notes_data:
            return render_template('viewnotes.html',notes_data=notes_data)
        else:
            flash('could not fetch notes data')
            return redirect(url_for('viewallnotes'))
    else:
        flash('pls login to view notes')
        return redirect(url_for('userlogin'))
@app.route('/deletenotes/<nid>')
def deletenotes(nid):
    if session.get('user'):
        cursor=mydb.cursor(buffered=True) 
        cursor.execute('select userid from users where useremail=%s',[session.get('user')])
        user_id=cursor.fetchone()
        cursor.execute('delete from notes where nid=%s and added_by=%s',[nid,user_id[0]])
        mydb.commit()
        flash('notes deleted successfully')
        return redirect(url_for('viewallnotes'))
    else:
        flash('to delete notes pls login first')           
        return redirect(url_for('userlogin'))
# update note route
@app.route('/updatenotes/<nid>', methods=['GET', 'POST'])
def updatenotes(nid):
    if session.get('user'):
        cursor=mydb.cursor(buffered=True)
        if request.method=='POST':
            title=request.form['title']
            description=request.form['description']
            cursor.execute('update notes set title=%s,description=%s where nid=%s',[title,description,nid])
            mydb.commit()
            flash('note updated successfully')
            return redirect(url_for('viewallnotes'))
        else:
            cursor.execute('select * from notes where nid=%s',[nid])
            notes_data=cursor.fetchone()
            if notes_data:
                return render_template('updatenotes.html',notes_data=notes_data)
            else:
                flash('could not fetch the note data')
                return redirect(url_for('viewallnotes'))
    else:
        flash('pls login to update the note')
    return redirect(url_for('userlogin'))
@app.route('/uploadfile',methods=['GET','POST'])
def uploadfile():
    if session.get('user'):
        if request.method=='POST':
            file_data=request.files['file-upload']
            fname=file_data.filename
            f_data=file_data.read()
            folename=file_data.read()
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            cursor.execute('insert into filesdata(fname,fdata,added_by)values(%s,%s,%s)',[fname,f_data,user_id[0]])
            mydb.commit()
            
            cursor.close()
            flash('file added successfully')
            return redirect(url_for('dashboard'))
        else:
            flash('pls login to uploadfile')
@app.route('/viewallfiles')
def viewallfiles():
    if session.get('user'):
        cursor = mydb.cursor(buffered=True)
        cursor.execute('select fid,fname,created_at from filesdata where added_by=(select userid from users where useremail=%s)', [session.get('user')])
        all_filesdata = cursor.fetchall()
        print(all_filesdata)
        if all_filesdata:
            return render_template('dashboard.html', all_filesdata=all_filesdata)
        else:
            flash('Could not fetch file data')
            return redirect(url_for('dashboard'))
    else:
        flash('Please login to view all files')
        return redirect(url_for('userlogin'))
@app.route('/viewfile/<fid>')
def viewfiles(fid):
    if session.get('user'):
        cursor = mydb.cursor(buffered=True)
        cursor.execute('select fid,fname,created_at from filesdata where added_by=(select userid from users where useremail=%s)', [session.get('user')])
        filesdata=cursor.fetchone()
        print(type(filedata))
        bytes_array=BytesIO(filedata[2])
        print(type(bytes_array))
        return send_file(bytes_array,download_name=filedata[1],as_attachment=False)
    else:
        flash('pls login to view file')
        return redirect(url_for('userlogin'))
@app.route('/downloadfile/<fid>')
def download(fid):
    if session.get('user'):
        cursor = mydb.cursor(buffered=True)
        cursor.execute('select fid,fname,created_at from filesdata where added_by=(select userid from users where useremail=%s)', [session.get('user')])
        filesdata=cursor.fetchone()
        print(type(filedata))
        bytes_array=BytesIO(filedata[2])
        print(type(bytes_array))
        return send_file(bytes_array,download_name=filedata[1],as_attachment=True)
    else:
        flash('pls login to view file')
        return redirect(url_for('userlogin'))
@app.route('/deletefile/<fid>')
def deletefile(fid):
    if session.get('user'):
        cursor = mydb.cursor(buffered=True)
        cursor.execute('delete from filesdata where fid=%s',[fid])
        mydb.commit()
        flash('File deleted successfully')
        return redirect(url_for('viewallnotes'))
    else:
        flash('pls login to delete the note')
        return redirect(url_for('userlogin'))
        
app.run(use_reloader=True,debug=True)
