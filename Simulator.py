import os
import sys

Opcode_type = {
    '0110011': 'R',
    '0000011': 'I', '0010011': 'I', '1100111': 'I',
    '1101111': 'J',
    '0100011': 'S',
    '1100011': 'B',
    '0000000': 'bns'
}

Address_Register = {
    '00000': 'zero', '00001': 'ra', '00010': 'sp', '00011': 'gp', '00100': 'tp', '00101': 't0',
    '00110': 't1', '00111': 't2', '01000': 's0', '01001': 's1', '01010': 'a0', '01011': 'a1',
    '01100': 'a2', '01101': 'a3', '01110': 'a4', '01111': 'a5', '10000': 'a6', '10001': 'a7',
    '10010': 's2', '10011': 's3', '10100': 's4', '10101': 's5', '10110': 's6', '10111': 's7',
    '11000': 's8', '11001': 's9', '11010': 's10', '11011': 's11', '11100': 't3', '11101': 't4',
    '11110': 't5', '11111': 't6'
}

register_value = {reg: "0" * 32 for reg in Address_Register.values()}
register_value["sp"] = "00000000000000000000000101111100"

pc = [0]
firstPass = [True]
memory = {}

def binary(num, n=32):
    return format(num & (2**n - 1), f'0{n}b')

def bin2hex(bin_str, n=8):
    return f"0x{int(bin_str, 2):0{n}X}"

def create():
    for i in range(65536, 65536 + 128, 4):
        memory[i] = "0" * 32

def addReg(output_file):
    if firstPass[0]:
        firstPass[0] = False
        os.remove(output_file) if os.path.exists(output_file) else None
    s = f"0b{binary(pc[0], 32)} " + " ".join(f"0b{v}" for v in register_value.values())
    with open(output_file, 'a') as f:
        f.write(s + '\n')

def addmem(output_file, flag):

    if(flag == "w"):
        with open(output_file, 'w') as f:
            for m in sorted(memory.keys()):
                if 0x00010000 <= m <= 0x0001007C:
                    f.write(f"{bin2hex(binary(m, 32))}:0b{memory[m]}\n")    
    else:    
        with open(output_file, 'a') as f:
            for m in sorted(memory.keys()):
                if 0x00010000 <= m <= 0x0001007C:
                    f.write(f"{bin2hex(binary(m, 32))}:0b{memory[m]}\n")

def addmem2(output_file, flag, content):

    if(flag == "w"):
        with open(output_file, 'w') as f:
            f.write(content)
            for m in sorted(memory.keys()):
                if 0x00010000 <= m <= 0x0001007C:
                    f.write(f"{bin2hex(binary(m, 32))}:0b{memory[m]}\n")    
    else:    
        with open(output_file, 'a') as f:
            for m in sorted(memory.keys()):
                if 0x00010000 <= m <= 0x0001007C:
                    f.write(f"{bin2hex(binary(m, 32))}:0b{memory[m]}\n")

def bintodec(line):
    return int(line, 2) - (1 << len(line)) if line[0] == '1' else int(line, 2)

def bintodec_unsigned(line):
    return int(line, 2)

def S_type(line):
    imm = bintodec(line[0:7] + line[-12:-7])
    func3 = line[-15:-12]
    rs1 = Address_Register[line[-20:-15]]
    rs2 = Address_Register[line[-25:-20]]
    addr = bintodec(register_value[rs1]) + imm
    memory[addr] = register_value[rs2]

def B_type(line):
    imm = bintodec(line[0] + line[-8] + line[1:7] + line[-12:-8] + '0')
    func3 = line[-15:-12]
    rs1 = Address_Register[line[-20:-15]]
    rs2 = Address_Register[line[-25:-20]]
    if func3 == "000" and bintodec(register_value[rs1]) == bintodec(register_value[rs2]):
        pc[0] += imm
    elif func3 == "001" and bintodec(register_value[rs1]) != bintodec(register_value[rs2]):
        pc[0] += imm

def J_type(line):
    rd = Address_Register[line[-12:-7]]
    imm = bintodec(line[0] + line[12:20] + line[11] + line[1:11] + '0')
    register_value[rd] = binary(pc[0] + 4)
    pc[0] += imm

def I_type(line):
    opcode = line[-7:]
    rd = Address_Register[line[-12:-7]]
    func3 = line[-15:-12]
    rs1 = Address_Register[line[12:17]]
    imm = bintodec(line[0:12])
    rs1_val = bintodec(register_value[rs1])

    if opcode == "0000011" and func3 == "010":  # lw
        address = rs1_val + imm
        register_value[rd] = memory.get(address, "0" * 32)
    elif opcode == "0010011" and func3 == "000":  # addi
        register_value[rd] = binary(rs1_val + imm)
    elif opcode == "1100111" and func3 == "000":  # jalr
        register_value[rd] = binary(pc[0] + 4)
        pc[0] = (rs1_val + imm) & ~1
    else:
        print('unsupported instruction')
        addmem(output_file_path, 'a')
        return 1
    return 0

def R_type(line):
    funct7 = line[0:7]
    funct3 = line[17:20]
    rs2 = Address_Register[line[7:12]]
    rs1 = Address_Register[line[12:17]]
    rd = Address_Register[line[20:25]]
    val1 = bintodec(register_value[rs1])
    val2 = bintodec(register_value[rs2])

    if funct7 == "0100000" and funct3 == "000":  # sub
        register_value[rd] = binary(val1 - val2)
    elif funct7 == "0000000":
        if funct3 == "000":  # add
            register_value[rd] = binary(val1 + val2)
        elif funct3 == "010":  # slt
            register_value[rd] = binary(1 if val1 < val2 else 0)
        elif funct3 == "101":  # srl
            register_value[rd] = binary(val1 >> bintodec_unsigned(register_value[rs2]))
        elif funct3 == "110":  # or
            register_value[rd] = binary(val1 | val2)
        elif funct3 == "111":  # and
            register_value[rd] = binary(val1 & val2)

def bonus_type(line):
    funct3=line[17:20]
    funct7=line[0:7]
    imm=line[7:12]
    if line=="00000000000000000000000000000000": #halt
        pc[0]+=4
        addReg(output_file_path)
        addmem(output_file_path, 'a')
        quit()
    elif funct7=="0000000" and funct3=='010': #mul implementation
        rs2 = Address_Register[line[7:12]]
        rs1 = Address_Register[line[12:17]]
        rd = Address_Register[line[20:25]]
        val1 = bintodec(register_value[rs1])
        val2 = bintodec(register_value[rs2])
        register_value[rd]=binary(val1*val2)
    elif line=="00000000000000000001000000000000": #rst 
        register_value.clear()  
        register_value.update({reg: "0" * 32 for reg in Address_Register.values()})
        register_value["sp"] = "00000000000000000000000101111100"
    elif funct7=="0000000" and imm=="00000" and funct3=='011': #rvrs
        rs1 = Address_Register[line[12:17]]
        rd = Address_Register[line[20:25]]
        register_value[rd]=register_value[rs1][::-1]

input_file_path = sys.argv[1]
output_file_path = sys.argv[2]
create()

with open(input_file_path) as f:
    input_lines = f.readlines()
count=0
while pc[0] // 4 < len(input_lines):
    line_num = pc[0] // 4
    line = input_lines[line_num].strip()
    if len(line) != 32:
        print("Syntax error: Number of bits is not 32")
        addmem(output_file_path, 'a')
        exit()
    if not line:
        pc[0] += 4
        continue

    if line == "00000000000000000000000001100011":  # halt instruction
        addReg(output_file_path)
        break

    opcode = line[-7:]
    instr_type = Opcode_type.get(opcode, None)

    if instr_type == "R":
        funct7 = line[0:7]
        funct3 = line[17:20]
        if funct7 == "0000000":
            if funct3 not in ["000", "010", "101", "110", "111"]:
                print('unsupported instruction')
                addmem(output_file_path, 'a')
                exit()
        elif funct7 == "0100000":
            if funct3 != "000":
                print('unsupported instruction')
                addmem(output_file_path, 'a')
                exit()
        else:
            print('unsupported instruction')
            addmem(output_file_path, 'a')
            exit() 
        R_type(line)
        pc[0] += 4
    elif instr_type == "I":
        x = I_type(line)
        if(x == 1):
            exit()
        if opcode != "1100111":
            pc[0] += 4
    elif instr_type == "S":
        func3 = line[-15:-12]
        if func3 != "010":
            print('unsupported instruction')
            addmem(output_file_path, 'a')
            exit()
        S_type(line)
        pc[0] += 4
    elif instr_type == "B":
        old_pc = pc[0]
        imm = bintodec(line[0] + line[-8] + line[1:7] + line[-12:-8] + '0')
        func3 = line[-15:-12]
        if func3 not in ["000", "001"]:
            print("unsupported instruction")
            addmem(output_file_path, 'a')
            exit()
        if imm%4!=0:
            print ('immediate not a multiple of 4')
            addmem(output_file_path, 'a')
            exit()
        B_type(line)
        if pc[0] == old_pc:
            pc[0] += 4
    elif instr_type == "J":
        imm = bintodec(line[0] + line[-8] + line[1:7] + line[-12:-8] + '0')
        if imm%4!=0:
            print ('immediate not a multiple of 4')
            addmem(output_file_path, 'a')
            exit()
        J_type(line)
    elif instr_type == "bns":
        funct3=line[17:20]
        bonus_type(line)
        if funct3!="000":
            pc[0] += 4
    else:
        print('unsupported instruction')
        addmem(output_file_path, 'a')
        exit()
    register_value["zero"] = "0" * 32
    addReg(output_file_path)
addmem(output_file_path,'a')
