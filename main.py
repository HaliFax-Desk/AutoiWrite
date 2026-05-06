
import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QMenuBar, QMenu, QDialog, QTabWidget, QTextEdit)
from PyQt6.QtCore import Qt


class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('登录')
        self.setModal(True)
        self.setFixedSize(400, 300)
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        
        tabWidget = QTabWidget()
        
        cookieTab = QWidget()
        cookieLayout = QVBoxLayout(cookieTab)
        
        cookieLabel = QLabel('Cookie令牌:')
        self.cookieInput = QLineEdit()
        self.cookieInput.setPlaceholderText('请输入Cookie令牌')
        
        cookieLoginButton = QPushButton('登录')
        
        cookieLayout.addWidget(cookieLabel)
        cookieLayout.addWidget(self.cookieInput)
        cookieLayout.addWidget(cookieLoginButton)
        cookieLayout.addStretch()
        
        passwordTab = QWidget()
        passwordLayout = QVBoxLayout(passwordTab)
        
        accountLabel = QLabel('账户:')
        self.accountInput = QLineEdit()
        self.accountInput.setPlaceholderText('请输入账户')
        
        passwordLabel = QLabel('密码:')
        self.passwordInput = QLineEdit()
        self.passwordInput.setPlaceholderText('请输入密码')
        self.passwordInput.setEchoMode(QLineEdit.EchoMode.Password)
        
        passwordLoginButton = QPushButton('登录')
        
        passwordLayout.addWidget(accountLabel)
        passwordLayout.addWidget(self.accountInput)
        passwordLayout.addWidget(passwordLabel)
        passwordLayout.addWidget(self.passwordInput)
        passwordLayout.addWidget(passwordLoginButton)
        passwordLayout.addStretch()
        
        tabWidget.addTab(cookieTab, 'Cookie令牌')
        tabWidget.addTab(passwordTab, '账号密码')
        
        layout.addWidget(tabWidget)


class AutoiWriteWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
    
    def initUI(self):
        self.setWindowTitle('AutoiWrite')
        self.setGeometry(100, 100, 900, 600)
        
        self.createMenuBar()
        self.createCentralWidget()
    
    def createMenuBar(self):
        menubar = self.menuBar()
        
        selectMenu = menubar.addMenu('选择')
        selectMenu.addAction('选项1')
        selectMenu.addAction('选项2')
        selectMenu.addSeparator()
        selectMenu.addAction('退出')
        
        loginMenu = menubar.addMenu('登录')
        loginMenu.addAction('登录')
        loginMenu.addAction('登出')
        
        statusMenu = menubar.addMenu('状态')
        statusMenu.addAction('查看状态')
        statusMenu.addAction('刷新状态')
        
        aboutMenu = menubar.addMenu('关于')
        aboutMenu.addAction('关于AutoiWrite')
        aboutMenu.addAction('帮助')
    
    def createCentralWidget(self):
        centralWidget = QWidget()
        self.setCentralWidget(centralWidget)
        
        mainLayout = QHBoxLayout(centralWidget)
        
        leftWidget = QWidget()
        leftLayout = QVBoxLayout(leftWidget)
        
        topBar = QHBoxLayout()
        loginButton = QPushButton('登录')
        loginButton.clicked.connect(self.showLoginDialog)
        
        self.accountLabel = QLabel('')
        self.accountLabel.setStyleSheet('font-size: 14px;')
        
        topBar.addWidget(loginButton)
        topBar.addWidget(self.accountLabel)
        topBar.addStretch()
        
        leftLayout.addLayout(topBar)
        leftLayout.addStretch()
        
        rightWidget = QWidget()
        rightLayout = QVBoxLayout(rightWidget)
        
        consoleTitle = QLabel('命令行输出')
        consoleTitle.setStyleSheet('font-size: 14px; font-weight: bold; margin-bottom: 5px;')
        
        self.consoleOutput = QTextEdit()
        self.consoleOutput.setReadOnly(True)
        self.consoleOutput.setStyleSheet('background-color: #1e1e1e; color: #d4d4d4; font-family: Consolas; font-size: 12px;')
        
        rightLayout.addWidget(consoleTitle)
        rightLayout.addWidget(self.consoleOutput)
        
        mainLayout.addWidget(leftWidget, stretch=1)
        mainLayout.addWidget(rightWidget, stretch=2)
    
    def showLoginDialog(self):
        dialog = LoginDialog(self)
        dialog.exec()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = AutoiWriteWindow()
    window.show()
    sys.exit(app.exec())

