
import socket
import threading
import tkinter as tk
import tkinter.messagebox
from datetime import datetime, date

LIGHT_BLACK = "#1C1E1E" 
LIGHT_BLUE = '#ADD8E6'
LIGHT_GREEN = '#90EE90' 
LIGHT_SGREEN = '#20B2AA'

class ServerApp(tk.Tk):

    def __init__(self, server_host=None, server_port=None):
        super().__init__()
        self.title("Gateway Debugging Tool: GD1.0.0")
        self.protocol("WM_DELETE_WINDOW", self.close_escape)
        self.server_host = server_host
        self.server_port = server_port
        self.closed_flag = threading.Event()
        self.connected_clients = []
        self.clients = {}
        self.client_threads = {}
        self.lock = threading.Lock()         
        if not self.server_host or not self.server_port:
            self.set_server_details() 
        self.csq_value = None
        self.cstatus_value = None
        self.S1_value = None
        self.S2_value = None
        self.NPRES_value = None
        self.bat_value = None
        self.ccid_value = None
        self.smode_value = None
        self.apn_value = None
        self.ip_value = None
        self.port_value = None
        self.apn1_value = None
        self.ip1_value = None
        self.port1_value = None
        self.r_value = None
        self.y_value = None
        self.b_value = None
        self.pwr_value = None
        self.rf_value = None
        self.serial_value = None
        self.tr_f = 0
        self.tt_f = 0
        self.flag2 = 0
        self.flag3 = 0
        self.flag4 = 0
        self.flag5 = 0
        self.pw = 0
        self.raw = 0
        self.create_window_controls()
        self.entry_frame()
        self.send_frame()
        self.button_frame()
        self.button_frame1()
        self.client_frame()
        self.create_controls()
        self.fetch_datetime()

    def fetch_datetime(self):
        current_time = datetime.now().strftime("%I:%M:%S %p")
        self.time_label.config(text=current_time)
        day = date.today()
        self.date_label.config(text=day)
        self.after(1000, self.fetch_datetime)

    def set_server_details(self):
        self.withdraw()
        dialog = ServerDetailsDialog(self)
        self.wait_window(dialog)  
        
        if dialog.server_ip and dialog.server_port:
            self.server_host = dialog.server_ip
            self.server_port = dialog.server_port
            self.deiconify()  
            self.start_server()
           
        else:
            self.close_escape() 

    def start_server(self):
        if not self.server_host or not self.server_port:
            tk.messagebox.showerror("Error", "Please enter Server IP Address and Port")
            return
        try:
            self.server_port = int(self.server_port)
        except ValueError:
            tk.messagebox.showerror("Error", "Port must be a number")
            return
        server_thread = threading.Thread(target=self.run_server)
        server_thread.start()

    def run_server(self):
        try:
            if ":" in self.server_host:
                server_socket = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
            else:
                server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            
            server_socket.bind((self.server_host, self.server_port))
            server_socket.listen(5)

            while not self.closed_flag.is_set():
                client_socket, client_address = server_socket.accept()
                with self.lock:
                    if len(self.clients) > 0:
                        client_socket.sendall(b"Server busy: only one client allowed.\n")
                        client_socket.close()
                        continue
                    self.client_threads[client_address] = threading.Thread(target=self.receive_data, args=(client_socket,))
                    self.client_threads[client_address].start()
                    self.clients[client_address] = client_socket
                    self.connected_clients.append(client_address)
                self.update_connection_label()
                self.sign_on_button.config(state=tk.NORMAL) 
                self.sign_on1_button.config(state=tk.NORMAL) 
                self.raw_button.config(state=tk.NORMAL)

        except socket.error as e:
            tk.messagebox.showerror("Socket Error", f"Failed to start server\nEnter valid IP and port: {e}")
            self.close_escape() 

    def receive_data(self, client_socket):
        client_address = client_socket.getpeername()
        dt = datetime.now().strftime("%I:%M:%S")
        while not self.closed_flag.is_set():
            try:
                data = client_socket.recv(4096)
                if not data:              
                    received_data = f"{dt} Client {client_address} disconnected"
                    self.received_data_text.insert(tk.END, received_data)
                    self.received_data_text.see(tk.END)
                    client_socket.close()
                    with threading.Lock():
                        if client_address in self.clients:
                            del self.clients[client_address]
                        if client_address in self.connected_clients:
                            self.connected_clients.remove(client_address)
                    self.update_connection_label()
                    break
 
                if data:
                    print(data)
                    
                    if (self.raw == 1):
                        self.received_data_text.insert(tk.END, data)
                        self.received_data_text.see(tk.END)
                    
                    try:
                        decoded_data = data.decode('utf-8')  # Decode bytes to string
                        if self.flag4 == 1 and self.flag4 is not None:
                            if any(substring in decoded_data for substring in ["RDY", "+CPIN: READY", "SMS DONE", "PB DONE"]):
                                print_data = f"\nSIM OK\n"                           
                                self.received_data_text.insert(tk.END, print_data)
                                self.received_data_text.see(tk.END)
                                for client, client_socket in list(self.clients.items()):
                                    command5 = "AT+CGREG?"
                                    try:
                                        dt = datetime.now().strftime("%I:%M:%S")
                                        client_socket.sendall((command5 + '\r\n').encode('utf-8'))
                                        if (self.raw == 1):
                                            print_data = f"\n[TX{dt}]--[AT+CGREG?]\n"                          
                                            self.received_data_text.insert(tk.END, print_data)
                                            self.received_data_text.see(tk.END)
                        
                                        self.flag5 = 1 
                                    except ValueError:
                                        print("Invalid hexadecimal input")
                                
                            elif any(substring in decoded_data for substring in ["+CPIN: NOT READY", "+SIMCARD: NOT AVAILABLE", "+CME ERROR: SIM not inserted", "+CME ERROR: SIM failure"]):
                                print_data = f"\nSIM ERROR - CHECK SIM AND SLOT\n"                           
                                self.received_data_text.insert(tk.END, print_data)
                                self.received_data_text.see(tk.END)

                            self.flag4 = 0

                        if self.flag5 == 1 and self.flag5 is not None:
                            if any(substring in decoded_data for substring in ["+CGREG: 0,1", "+CGREG: 1,1", "+CGREG: 0,5", "+CGREG: 1,5"]):
                                print_data = f"\nREGISTRATION OK\n"                           
                                self.received_data_text.insert(tk.END, print_data)
                                self.received_data_text.see(tk.END)

                            elif any(substring in decoded_data for substring in ["+CGREG: 0,2", "+CGREG: 1,2", "+CGREG: 0,3", "+CGREG: 0,0"]):
                                print_data = f"\nREGISTRATION ERROR\n"                           
                                self.received_data_text.insert(tk.END, print_data)
                                self.received_data_text.see(tk.END)
                                print_data = f"\n---\n"                           
                                self.received_data_text.insert(tk.END, print_data)
                                self.received_data_text.see(tk.END)

                                #self.flag5 = 0

                        if any(substring in decoded_data for substring in ["ERROR", "RDY", "RESET MODEM", "SMS DONE", "PB DONE"]) and not any(substring in decoded_data for substring in ["+CME ERROR: SIM not inserted", "+CME ERROR: SIM failure"]):
                                print_data = f"\nCLICK ON CSTART\n"                           
                                self.received_data_text.insert(tk.END, print_data)
                                self.received_data_text.see(tk.END) 

                    except UnicodeDecodeError:
                            try:
                                decoded_data = ' '.join(f'{byte:02X}' for byte in data)  
                            except Exception as e:
                                decoded_data = data  

                    if self.flag2 == 1 and self.tr_f == 0 and self.flag2 is not None:
                        response_data = decoded_data
                        key_value_pairs = [line.strip() for line in response_data.split("\n") if line.strip()]
                        #print("Key-Value Pairs:", key_value_pairs) 
                        key_value_dict = {}

                        for pair in key_value_pairs:
                            if ":" in pair: 
                                key, value = pair.split(":", 1)
                                key_value_dict[key.strip()] = value.strip().rstrip(',')

                        for key in key_value_dict:
                            try:
                                if key.upper() == "SERIAL":
                                    self.serial_value = int(key_value_dict[key])
                                    dt = datetime.now().strftime("%I:%M:%S")
                                    print_data = f"\n---\n"                           
                                    self.received_data_text.insert(tk.END, print_data)
                                    self.received_data_text.see(tk.END)
                                    print_data = f"\n[{dt}] GATEWAY ID - [{self.serial_value}]   DEBUG REPORT\n"
                                    self.received_data_text.insert(tk.END, print_data)
                                    self.received_data_text.see(tk.END)

                                elif key.upper() == "APN":
                                    self.apn_value = key_value_dict[key]
                                    if self.apn_value is None:
                                        print_data = f"\nAPN ERROR\n"                           
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "APN1":
                                    self.apn1_value = key_value_dict[key]
                                    if self.apn1_value is None:
                                        print_data = f"\nAPN1 ERROR\n"                           
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "IP":
                                    self.ip_value = key_value_dict[key]
                                    if self.ip_value is None:
                                        print_data = f"\nIP ERROR\n"                           
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "IP1":
                                    self.ip1_value = key_value_dict[key]
                                    if self.ip1_value is None:
                                        print_data = f"\nIP1 ERROR\n"                           
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "PORT":
                                    self.port_value = key_value_dict[key]
                                    if self.port_value is None:
                                        print_data = f"\nPORT ERROR\n"                           
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "PORT1":
                                    self.port1_value = key_value_dict[key]
                                    if self.port1_value is None:
                                        print_data = f"\nPORT1 ERROR\n"                           
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)
                                    
                                elif key.upper() == "CSQ":
                                    self.csq_value = int(key_value_dict[key])
                                    if self.csq_value is not None:
                                        if self.csq_value < 15:
                                            print_data = f"\nLOW RSSI, {self.csq_value} - CHECK ANTENNA CONNECTION\n"
                                        elif self.csq_value == 99:
                                            print_data = f"\nANTENNA ERROR\n"
                                        else:
                                            print_data = f"\nRSSI IS FINE, {self.csq_value}\n"
                                    else:
                                        print_data = "\nCSQ VALUE IS ZERO\nCHECK ANTENNA CONNECTION\n"
                                    self.received_data_text.insert(tk.END, print_data)
                                    self.received_data_text.see(tk.END)

                                elif key.upper() == "CSTATUS":
                                    self.cstatus_value = int(key_value_dict[key])
                                    if self.cstatus_value == 1:
                                        print_data = "\nGATEWAY IS ALREADY CONNECTED\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "S1":
                                    self.S1_value = int(key_value_dict[key])
                                    if self.S1_value != 1:
                                        print_data = "\nSIM 1 IS NOT PRESENT\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "S2":
                                    self.S2_value = int(key_value_dict[key])
                                    if self.S2_value != 1:
                                        print_data = "\nSIM 2 IS NOT PRESENT\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "BAT":
                                    self.bat_value = int(key_value_dict[key])
                                    if self.bat_value != 1:
                                        print_data = "\nBATTERY LOW OR NOT PRESENT, CHECK SUPPLY\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "NPRES":
                                    self.NPRES_value = int(key_value_dict[key])
                                    if self.NPRES_value != 1:
                                        print_data = "\nNETWORK NOT PRESENT\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "R":
                                    self.r_value = int(key_value_dict[key])
                                    if self.r_value != 1:
                                        print_data = "\nR PHASE ABSENT\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "Y":
                                    self.y_value = int(key_value_dict[key])
                                    if self.y_value != 1:
                                        print_data = "\nY PHASE ABSENT\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "B":
                                    self.b_value = int(key_value_dict[key])
                                    if self.b_value != 1:
                                        print_data = "\nB PHASE ABSENT\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "PWROFF":
                                    self.pwr_value = int(key_value_dict[key])
                                    if self.pwr_value == 1:
                                        print_data = "\nGATEWAY IS ON BACKUP\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "RF":
                                    self.rf_value = int(key_value_dict[key])
                                    if self.rf_value != 1:
                                        print_data = "\nRF ABSENT\n"
                                        self.received_data_text.insert(tk.END, print_data)
                                        self.received_data_text.see(tk.END)

                                elif key.upper() == "+CCID":
                                    self.ccid_value = key_value_dict[key].strip()
                                    if self.ccid_value == "":
                                        print_data = "\nCCID NOT AVAILABLE\n"
                                    else:
                                        print_data = f"\nCCID OF SIM IS {self.ccid_value}\n"
                                    self.received_data_text.insert(tk.END, print_data)
                                    self.received_data_text.see(tk.END)

                                elif key.upper() == "SMODE":
                                    self.smode_value = int(key_value_dict[key])
                                    if self.smode_value == 1:
                                        print_data = f"\nSLAVE SIM MODE\n"
                                    else:
                                        print_data = f"\nMASTER SIM MODE\n"
                                    self.received_data_text.insert(tk.END, print_data)
                                    self.received_data_text.see(tk.END)

                            except ValueError:
                                print(f"{key} value is not a valid integer")

                        if self.csq_value > 15 and self.cstatus_value == 0 and (self.S1_value == 1 or self.S2_value == 1):
                            print_data = f"\nPROCEED TO DEBUG MODULE\n"                           
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)
                        else:
                            print_data = f"\n---\n"                           
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)

                        self.flag2 = 0

                    hex_data = bytearray(data)
                    if hex_data:
                        if self.tr_f == 1 and self.tr_f is not None:
                            if hex_data[:6] == b'\x0D\x0A\x4F\x4B\x0D\x0A':  
                                #print("tr ok")                                
                                self.tr_f = 0
                                received_data = f"\nCLICK ON START\n"
                                self.received_data_text.insert(tk.END, received_data)  
                                self.received_data_text.see(tk.END)
                                self.sign_on3_button.config(state=tk.NORMAL)
                                
                        if self.tt_f == 1 and self.tt_f is not None:
                            if hex_data[:6] == b'\x0D\x0A\x4F\x4B\x0D\x0A':  
                                self.flag3 = 1
                                #print("TT Ok")
                                received_data = f"\nMODULE IS IN DEBUG MODE....NOW CLICK ON CSTART\n"
                                self.received_data_text.insert(tk.END, received_data)  
                                self.received_data_text.see(tk.END)                        
                                self.tt_f = 0
                                self.sign_on2_button.config(state=tk.NORMAL)
                                                               
            except Exception as e:
                del self.clients[client_address]
                self.connected_clients.remove(client_address)
                self.update_connection_label()
                #print(f"Error in receive_data xx: {e}")
                print_data = "\nError in receive_data xx: {e}\n"
                self.received_data_text.insert(tk.END, print_data)
                self.received_data_text.see(tk.END)
                self.tr_f = 0
                self.tt_f = 0
                self.flag2 = 0
                break

    def update_connection_label(self):
        num_clients = len(self.clients)
        dt = datetime.now().strftime("%I:%M:%S")
        if not self.connected_clients or num_clients == 0:
            received_data = f"\n[{dt}]--[No client connected]\n"
            self.received_data_text.insert(tk.END, received_data)  
            self.received_data_text.see(tk.END)
        else:
            client_list = "\n".join(str(client) for client in self.connected_clients)
            received_data = f"\n[{dt}]--[Connected Client:{client_list}]\n"
            self.received_data_text.insert(tk.END, received_data)  
            self.received_data_text.see(tk.END)

    def auto_debug(self):
        command1 = "AT+TR"  
        with threading.Lock():
            for client_address, client_socket in list(self.clients.items()):
                try:
                    dt = datetime.now().strftime("%I:%M:%S")
                    client_socket.sendall((command1 + '\r\n').encode('utf-8'))
                    self.tr_f = 1
                    self.tt_f = 0
                    #self.pw = 0
                    #print(f"Sent command {command1} to client {client_address}")
                    if (self.raw == 1):
                        print_data = f"\n[TX{dt}]--[AT+TR]\n"                          
                        self.received_data_text.insert(tk.END, print_data)
                        self.received_data_text.see(tk.END)
                    else:
                        print_data = f"\n🤔**\n"                           
                        self.received_data_text.insert(tk.END, print_data)
                        self.received_data_text.see(tk.END)
                    
                except Exception as e:
                    print(f"Error sending command to client {client_address}: {e}")
    
    def debuginfo(self): 
        with threading.Lock():
            for client, client_socket in list(self.clients.items()):
                command2 = "AT+DEBUGINFO"
                try:
                    dt = datetime.now().strftime("%I:%M:%S")
                    client_socket.sendall((command2 + '\r\n').encode('utf-8'))
                   # print("sent debuginfo")
                    if (self.raw == 1):
                        print_data = f"\n[TX{dt}]--[AT+DEBUGINFO]\n"                          
                        self.received_data_text.insert(tk.END, print_data)
                        self.received_data_text.see(tk.END)
                    self.flag2 = 1

                except ValueError:
                    print("Invalid hexadecimal input")

    def CPIN(self): 
        with threading.Lock():
            for client, client_socket in list(self.clients.items()):                                           
                command5 = "AT+CPIN?"
                try:
                    dt = datetime.now().strftime("%I:%M:%S")
                    client_socket.sendall((command5 + '\r\n').encode('utf-8'))
                    #print(f"sent cpin{command5}")
                    if (self.raw == 1):
                        print_data = f"\n[TX{dt}]--[AT+CPIN?]\n"                          
                        self.received_data_text.insert(tk.END, print_data)
                        self.received_data_text.see(tk.END)
                    self.flag4 = 1
                except ValueError:
                    print("Invalid hexadecimal input")

    def module_debug(self):
        command1 = "AT+TT"  
        with threading.Lock():
            for client_address, client_socket in list(self.clients.items()):
                try:
                    dt = datetime.now().strftime("%I:%M:%S")
                    client_socket.sendall((command1 + '\r\n').encode('utf-8'))
                    self.tt_f = 1
                    #print(f"Sent command {command1} to client {client_address}")
                    self.tr_f = 0
                    #self.pw = 0
                    if (self.raw == 1):
                        print_data = f"\n[TX{dt}]--[AT+TT]\n"                          
                        self.received_data_text.insert(tk.END, print_data)
                        self.received_data_text.see(tk.END)
                    else:
                        print_data = f"\n🤔**\n"                           
                        self.received_data_text.insert(tk.END, print_data)
                        self.received_data_text.see(tk.END)
                except Exception as e:
                    print(f"Error sending command to client {client_address}: {e}")

    def send_command(self):
        with threading.Lock():    
            for client_address, client_socket in list(self.clients.items()):
                command_to_send = self.send_entry.get()
                if command_to_send:
                    self.pw = 1
                    self.raw = 1
                    if ' ' in command_to_send:
                        try:
                            dt = datetime.now().strftime("%I:%M:%S")
                            bytes_command = bytes.fromhex(command_to_send.replace(' ', ''))
                            client_socket.sendall(bytes_command)
                            received_data = f"\n[TX{dt}]--[{command_to_send}]\n"
                            self.received_data_text.insert(tk.END, received_data)  
                            self.received_data_text.see(tk.END)
                        except ValueError:
                            print("Invalid hexadecimal input")
                    else:
                        try:
                            dt = datetime.now().strftime("%I:%M:%S")
                            client_socket.sendall((command_to_send + '\r\n').encode('utf-8'))
                            received_data = f"\n[TX{dt}]--[{command_to_send}]\n"
                            self.received_data_text.insert(tk.END, received_data) 
                            self.received_data_text.see(tk.END)
                        except Exception as e:
                            print(f"Error sending command to client {client_address}: {e}")
                    
    def close_escape(self):
        self.closed_flag.set() 
        for client_socket in self.clients.values():
            client_socket.close()

        self.after(10, self.destroy)
    
    def RESET_MODEM(self):
        with threading.Lock():
            for client, client_socket in list(self.clients.items()):
                command1 = "AT+TESTMODEM"
                if command1:
                    try:
                        dt = datetime.now().strftime("%I:%M:%S")
                        client_socket.sendall((command1 + '\r\n').encode('utf-8'))
                        if (self.raw == 1):
                            print_data = f"\n[TX{dt}]--[AT+TESTMODEM]\n"                          
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)
                        else:
                            print_data = f"\n{dt} command sent successfully\n"
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)                       
                    except ValueError:
                        print("Invalid  input")

    def RESET_GATEWAY(self):
        with threading.Lock():
            for client, client_socket in list(self.clients.items()):
                command1 = "AT+TEST*!@!#BB"
                if command1:
                    try:
                        dt = datetime.now().strftime("%I:%M:%S")
                        client_socket.sendall((command1 + '\r\n').encode('utf-8'))
                        if (self.raw == 1):
                            print_data = f"\n[TX{dt}]--[AT+TEST*!@!#BB]\n"                          
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)
                        else:
                            print_data = f"\n{dt} command sent successfully\n"
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)                         
                    except ValueError:
                        print("Invalid  input")
    
    def MASTER_SIM(self):
        with threading.Lock():
            for client, client_socket in list(self.clients.items()):
                command1 = "AT+SIMSWITCHM"
                if command1:
                    try:
                        dt = datetime.now().strftime("%I:%M:%S")
                        client_socket.sendall((command1 + '\r\n').encode('utf-8'))
                        if (self.raw == 1):
                            print_data = f"\n[TX{dt}]--[AT+SIMSWITCHM]\n"                          
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)
                        else:
                            print_data = f"\n{dt} command sent successfully\n"
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)                         
                    except ValueError:
                        print("Invalid  input")

    def SLAVE_SIM(self):
        with threading.Lock():
            for client, client_socket in list(self.clients.items()):
                command1 = "AT+SIMSWITCHS"
                if command1:
                    try:
                        dt = datetime.now().strftime("%I:%M:%S")
                        client_socket.sendall((command1 + '\r\n').encode('utf-8'))
                        if (self.raw == 1):
                            print_data = f"\n[TX{dt}]--[AT+SIMSWITCHS]\n"                          
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)
                        else:
                            print_data = f"\n{dt} command sent successfully\n"
                            self.received_data_text.insert(tk.END, print_data)
                            self.received_data_text.see(tk.END)                          
                    except ValueError:
                        print("Invalid  input")

    def create_window_controls(self):
        window_controls_frame = tk.Frame(self,bg=LIGHT_BLACK)
        window_controls_frame.pack(side="top", fill="x")
        self.time_label = tk.Label(window_controls_frame, text="",bg=LIGHT_BLACK,fg =LIGHT_BLUE, font=("Arial", 12))
        self.time_label.pack(side="left", padx=10)
        self.date_label = tk.Label(window_controls_frame, text="",bg=LIGHT_BLACK,fg =LIGHT_BLUE, font=("Arial", 12))
        self.date_label.pack(side="right", padx=10)
        self.label2 = tk.Label(self, text=f"Server is listening on \n IP =  {self.server_host}, port = {self.server_port}", font=("Arial", 15), fg=LIGHT_SGREEN,bg='black')
        self.label2.pack(padx=5, pady=10)
    
    def pw_check(self):
        pw = self.pw_entry.get()
        if (pw == "manas@007"):
            self.send_button.config(state=tk.NORMAL)
            self.reset1_button.config(state=tk.NORMAL)
            self.RESET_button.config(state=tk.NORMAL)
            self.send_label.config(state=tk.NORMAL)
            self.SLAVE_button.config(state=tk.NORMAL)
            self.MASTER_button.config(state=tk.NORMAL)
            self.raw_button.config(state=tk.NORMAL)
            '''received_data = f"\nEnjoy the PRO version 🙂\n"
            self.received_data_text.insert(tk.END, received_data)  
            self.received_data_text.see(tk.END)'''
            tk.messagebox.showerror("Success", "Enjoy the PRO version 🙂")
            self.pw = 1
            self.sign_on3_button.config(text="DINFO")
            self.sign_on_button.config(text="TR")
            self.sign_on1_button.config(text="TT")
            self.sign_on2_button.config(text="CPIN?")            
        else:
            '''received_data = f"\nPlease try with different code 😒\n"
            self.received_data_text.insert(tk.END, received_data)  
            self.received_data_text.see(tk.END)'''
            tk.messagebox.showerror("Failure", "Please try with different code 😒")
            self.send_button.config(state=tk.DISABLED)
            self.reset1_button.config(state=tk.DISABLED)
            self.RESET_button.config(state=tk.DISABLED)
            self.send_label.config(state=tk.DISABLED)
            self.MASTER_button.config(state=tk.DISABLED)
            self.SLAVE_button.config(state=tk.DISABLED)
            self.pw = 0
            self.sign_on3_button.config(text="START")
            self.sign_on_button.config(text="AUTO DEBUG ➡️")
            self.sign_on1_button.config(text="MODULE DEBUG ➡️")
            self.sign_on2_button.config(text="CSTART")
        self.pw_entry.delete(0, tk.END)

    def toggle_raw(self):
        if self.raw == 1: 
           self.raw = 0 
           tk.messagebox.showerror("message", "RAW Data Disabled")
           '''received_data = f"\nRAW DATA desabled\n"
           self.received_data_text.insert(tk.END, received_data)  
           self.received_data_text.see(tk.END)'''
        else: 
            self.raw = 1
            tk.messagebox.showerror("message", "RAW Data Enabled")
            '''received_data = f"\nRAW DATA Enabled\n"
            self.received_data_text.insert(tk.END, received_data)  
            self.received_data_text.see(tk.END)'''
    
    def entry_frame(self):
        entry_frame = tk.Frame(self,  bg='black')   
        self.send_label = tk.Label(entry_frame, text="Enter command :", font=("Arial", 14), bg='black',fg=LIGHT_BLUE)
        self.send_label.pack(side="left", padx=5)
        self.send_label.config(state=tk.DISABLED)
        self.send_entry = tk.Entry(entry_frame, width=90,bg='black', fg='white')
        self.send_entry.pack(side="left", padx=10)
        entry_frame.pack(padx=10)
    
    def send_frame(self):
        send_frame = tk.Frame(self,  bg='black')   
        self.send_button = tk.Button(send_frame, text="Send", font=("Arial", 12),bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.send_command)
        self.send_button.pack(side="left", padx=5, pady=5)
        self.send_button.config(state=tk.DISABLED)
        send_frame.pack()

    def button_frame(self):
        
        button_frame = tk.Frame(self,  bg='black')
        self.sign_on_button = tk.Button(button_frame, text = "AUTO DEBUG ➡️", font=("Arial", 10), bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.auto_debug)
        self.sign_on_button.pack(side="left", padx=5, pady=5)
        self.sign_on_button.config(state=tk.DISABLED)
        
        self.sign_on3_button = tk.Button(button_frame, text ="START",font=("Arial", 10), bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.debuginfo)
        self.sign_on3_button.pack(side="left", padx=5, pady=5)
        self.sign_on3_button.config(state=tk.DISABLED)

        self.sign_on1_button = tk.Button(button_frame, text= "MODULE DEBUG ➡️", font=("Arial", 10), bg=LIGHT_BLACK, fg=LIGHT_BLUE,command=self.module_debug)
        self.sign_on1_button.pack(side="left", padx=5, pady=5)
        self.sign_on1_button.config(state=tk.DISABLED)

        self.sign_on2_button = tk.Button(button_frame, text="CSTART", font=("Arial", 10), bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.CPIN)
        self.sign_on2_button.pack(side="left", padx=5, pady=5)
        self.sign_on2_button.config(state=tk.DISABLED)

        self.raw_button = tk.Button(button_frame, text="RAW DATA", font=("Arial", 10), bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.toggle_raw)
        self.raw_button.pack( side="left", padx=5, pady=5)
        self.raw_button.config(state=tk.DISABLED)

        button_frame.pack()

    def button_frame1(self):
        button_frame1 = tk.Frame(self,  bg='black')
        self.reset1_button = tk.Button(button_frame1, text="MRESET", font=("Arial", 10), bg=LIGHT_BLACK, fg=LIGHT_BLUE,command=self.RESET_MODEM)
        self.reset1_button.pack(side="left", padx=5, pady=5)
        self.reset1_button.config(state=tk.DISABLED)
        self.RESET_button = tk.Button(button_frame1, text="GRESET", font=("Arial", 10), bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.RESET_GATEWAY)
        self.RESET_button.pack(side="left", padx=5, pady=5)
        self.RESET_button.config(state=tk.DISABLED)

        self.MASTER_button = tk.Button(button_frame1, text="MASTER SIM", font=("Arial", 10), bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.MASTER_SIM)
        self.MASTER_button.pack(side="left", padx=5, pady=5)
        self.MASTER_button.config(state=tk.DISABLED)

        self.SLAVE_button = tk.Button(button_frame1, text="SLAVE SIM", font=("Arial", 10), bg=LIGHT_BLACK,fg=LIGHT_BLUE, command=self.SLAVE_SIM)
        self.SLAVE_button.pack(side="left", padx=5, pady=5)
        self.SLAVE_button.config(state=tk.DISABLED)
        
        button_frame1.pack()

    def client_frame(self):  
        client_frame = tk.Frame(self,  bg='black') 
        self.received_data_text = tk.Text(client_frame, font=("Arial", 10),bg=LIGHT_BLACK,fg=LIGHT_GREEN, height=25, width=105, wrap='word')
        '''scrollbar = tk.Scrollbar(client_frame, bg=LIGHT_BLACK, troughcolor='black')
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.received_data_text.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.received_data_text.yview,bg=LIGHT_BLACK)'''
        self.received_data_text.pack()
        self.send_entry.bind('<Return>', lambda event=None: self.send_command())
        client_frame.pack()
        
    def create_controls(self):
        controls_frame = tk.Frame(self,  bg='black')
        controls_frame.pack(side="bottom", fill="x")
        self.my_label = tk.Label(controls_frame, text="made by manas;)", font=("ITALIC", 9),bg='black', fg='white')
        self.my_label.pack(side="right", padx=10)
        self.pw_label = tk.Label(controls_frame, text="Enter Code for pro version:", font=("Arial", 10), bg='black', fg='white')
        self.pw_label.pack(side="left", padx=5, pady=10)
        self.pw_entry = tk.Entry(controls_frame, width=50,bg='black', fg='white')
        self.pw_entry.pack(side="left", padx=5, pady=10)       
        self.pw_button = tk.Button(controls_frame, text="Submit", font=("Arial", 10),  bg='black', fg='white', command=self.pw_check)
        self.pw_button.pack(side="left", padx=5, pady=10)
        self.pw_entry.bind('<Return>', lambda event=None: self.pw_check())

class ServerDetailsDialog(tk.Toplevel):

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent

        self.title("Create Server")
        self.server_ip = None
        self.server_port = None
        self.default_options = {
            "Select default option": {"ip": "", "port": ""},
            "2403:8600:2090:14::20 (Port: 4059)": {"ip": "2403:8600:2090:14::20", "port": "4059"},
            "2403:8600:2090:14::18 (Port: 4059)": {"ip": "2403:8600:2090:14::18", "port": "4059"},
            "220.2.227.201 (Port: 8989)": {"ip": "220.2.227.201", "port": "8989"},
            "192.10.8.201 (Port: 8989)": {"ip": "192.10.8.201", "port": "8989"}
        }

        self.default_selection = tk.StringVar(self)
        self.default_selection.set("Select Default IP and PORT")
    
        self.default_entry = tk.OptionMenu(self, self.default_selection, *self.default_options.keys(), command=self.update_ip_port)
        self.default_entry.grid(row=0, column=1, columnspan=2, padx=10, pady=10)
        
        #self.configure(bg=LIGHT_BLACK) 
        tk.Label(self, text="Server IP:", font=("ITALIC", 12)).grid(row=1, column=0, padx=10, pady=10)
        self.ip_entry = tk.Entry(self, width=45)
        self.ip_entry.grid(row=1, column=1, padx=10, pady=10)

        tk.Label(self, text="Server Port:", font=("ITALIC", 12)).grid(row=2, column=0, padx=10, pady=10)
        self.port_entry = tk.Entry(self,width=45)
        self.port_entry.grid(row=2, column=1, padx=10, pady=10)
        tk.Button(self, text="Submit",  font=("ITALIC", 12),  command=self.on_ok).grid(row=3, column=0, columnspan=2, padx=5, pady=10)
        #tk.Button(self, text="Close",  font=("ITALIC", 12),  command=self.destroy).grid(row=3, column=2, columnspan=2, padx=5, pady=10)

    def update_ip_port(self, selected_option):
        if selected_option and selected_option != "Select default option":
            selected_data = self.default_options[selected_option]
            self.ip_entry.delete(0, tk.END)
            self.ip_entry.insert(0, selected_data["ip"])
            self.port_entry.delete(0, tk.END)
            self.port_entry.insert(0, selected_data["port"])
        else:
            self.ip_entry.delete(0, tk.END)
            self.port_entry.delete(0, tk.END)
    
    def on_ok(self):
        self.server_ip = self.ip_entry.get()
        self.server_port = self.port_entry.get()

        if not self.server_ip or not self.server_port:
            tk.messagebox.showerror("Error", "Please enter Server IP Address and Port")
        else:
            self.parent.server_host = self.server_ip
            self.parent.server_port = self.server_port
            self.destroy()  


def launch_server_app():
    app = ServerApp()
    app.configure(bg="BLACK")
    app.bind("<`>", lambda e: app.close_escape())
    app.mainloop()


if __name__ == "__main__":
    launch_server_app()