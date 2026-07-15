# Imports go at the top
from microbit import *
import utime
import radio

#DO NOT CHANGE
TEMPERATURE = Image('99999:00900:00900:00900:00900')
LIGHT = Image('90000:90000:90000:90000:99999')
NOISE = Image('90009:99009:90909:90099:90009')
UP = Image('00900:09990:90909:00900:00900')
DOWN = Image('00900:00900:90909:09990:00900')

# Device configuration - adjust based on your device
MYID = b'04'        # This device's ID in hex
Device_ID = b'15'   # Partner device's ID in hex
setup = 'hub'       # Set to 'hub' or 'sat' (satellite)

def config_radiosetup(MYID, Device_ID, setup):
    '''
    Configures the radio address and settings for communication.
    Address is always HUB_ID + SATELLITE_ID regardless of device role.
    Inputs: MYID (bytes), Device_ID (bytes), setup (str)
    Returns: address (bytes)
    '''
    # Address is always HUB_ID + SATELLITE_ID regardless of role
    if setup == 'hub':
        address = MYID + Device_ID  # Hub ID first
    else:
        address = Device_ID + MYID  # Hub (partner) ID first
    
    # Print address and convert address for radio configuration
    print('Address:' + str(address))
    decimal_number = int.from_bytes(address, 'little')
    
    # set up the radio for a moderate range
    radio.config(power=6, address=decimal_number)
    radio.on()
    return address

def say_hello(MYID):
    '''
    Sends a hello message to establish communication with partner device.
    Message format: b'MYIDHI' e.g. b'04HI'
    Inputs: MYID 
    Returns: None
    '''
    # Create and send hello message following protocol MYID + b'HI'
    msg = MYID + b'HI'
    radio.send_bytes(msg)
    return

def receive_hello(Device_ID, state):
    '''
    Receives and validates hello message from partner device.
    Checks length, sender ID and hello message format.
    Inputs: Device_ID (bytes), state (str)
    Returns: state (str)
    '''
    incoming_msg = radio.receive_bytes()
    if incoming_msg != None:
        print('received ' + str(incoming_msg))
        # Verify message length, hello message should be 4 bytes (ID + HI)
        if len(incoming_msg) == 4:
            # Verify message is from correct device
            if incoming_msg[0:2] == Device_ID:
                # Verify message contains hello identifier
                if incoming_msg[2:4] == b'HI':
                    # Set state based on device role
                    if setup == 'hub':
                        state = 'hub_idle'
                    else:
                        state = 'sat_idle'
    return state

def choose_measurement(state):
    '''
    Allows hub user to select measurement type using buttons.
    Button A cycles through Temperature, Light, Noise.
    Button B confirms selection and changes state to hub_request.
    Inputs: state (str)
    Returns: measurement (bytes), state (str)
    '''
    # List of available measurements and their display images
    measurements = [b'T', b'L', b'N']
    display_images = [TEMPERATURE, LIGHT, NOISE]
    index = 0
    # Show initial measurement option
    display.show(display_images[index])
    while True:
        # Button A cycles through measurement options
        if button_a.was_pressed():
            index = (index + 1) % 3  # Loop back to 0 after index 2
            display.show(display_images[index])
        # Button B confirms selection and returns measurement
        if button_b.was_pressed():
            state = 'hub_request'
            return measurements[index], state

def send_request(measurement):
    '''
    Sends measurement request to satellite following protocol b'HRL000'.
    H = Hub, R = Request, L/T/N = measurement type, 000 = padding
    Inputs: measurement (bytes)
    Returns: time sent in milliseconds (int)
    '''
    # Build request message following protocol HR + measurement + padding
    msg = b'HR' + measurement + b'000'
    radio.send_bytes(msg)
    # Return time sent so hub can resend if no response within 1 second
    return utime.ticks_ms()

def parse_message_hub(state, measurement):
    '''
    Receives and parses measurement response from satellite.
    Verifies protocol, extracts measurement unit and calculates real value.
    Inputs: state (str), measurement (bytes)
    Returns: state (str), value (float), measurement_unit (bytes)
    '''
    incoming_msg = radio.receive_bytes()
    value = None
    measurement_unit = None
    if incoming_msg != None:
        # Only process message if in hub_request state
        if state == 'hub_request':
            # Verify message follows satellite measurement protocol b'SM...'
            if incoming_msg[0:2] == b'SM':
                # Extract measurement unit (byte 3) and raw value (bytes 4-6)
                measurement_unit = incoming_msg[2:3]
                raw_value = incoming_msg[3:6].decode()
                # Verify measurement unit matches what was requested
                if measurement_unit == measurement:
                    # Calculate real world value based on measurement type
                    if measurement_unit == b'T':
                        value = float(raw_value)  # Temperature in deg C
                    elif measurement_unit == b'L':
                        raw_value = float(raw_value)
                        value = (raw_value / 255) * 1000  # Convert to lux
                    elif measurement_unit == b'N':
                        raw_value = float(raw_value)
                        value = 30 + (raw_value / 255) * 70  # Convert to dB
                    # Update state to indicate measurement received
                    state = 'hub_received'
    return state, value, measurement_unit

def send_measurement(measurement):
    '''
    Measures requested value and sends to hub following protocol b'SML000'.
    S = Satellite, M = Measurement, L/T/N = type, 000 = measured value
    Inputs: measurement (bytes)
    Returns: None
    '''
    # Read appropriate sensor based on requested measurement type
    if measurement == b'T':
        value = temperature()           # Read temperature in deg C
    elif measurement == b'L':
        value = display.read_light_level()  # Read light level
    elif measurement == b'N':
        value = microphone.sound_level()    # Read noise level 
    # Pad value to 3 digits to maintain fixed message length
    padded_string = "{:03d}".format(value)
    byte_string = padded_string.encode()
    # Build and send message following protocol SM + measurement + value
    msg = b'SM' + measurement + byte_string
    radio.send_bytes(msg)

def parse_message_sat(state):
    '''
    Receives and processes messages from hub.
    Handles both measurement requests and acknowledgements.
    Inputs: state (str)
    Returns: state (str), time_sent (int), message (bytes)
    '''
    message = radio.receive_bytes()
    time_sent = None
    measurement = None
    if message != None:
        # If idle, check for measurement request from hub
        if state == 'sat_idle':
            # Verify message follows hub request protocol b'HR...'
            if message[0:2] == b'HR':
                # Extract measurement type and send measurement
                measurement = message[2:3]
                send_measurement(measurement)
                # Update state and record time sent
                state = 'sat_sent'
                time_sent = utime.ticks_ms()
        # If measurement sent, check for acknowledgement from hub
        if state == 'sat_sent':
            # Verify message follows acknowledgement protocol b'X...'
            if message[0:1] == b'X':
                # Verify correct message length
                if len(message) == 6:
                    state = 'sat_acknowledged'
    return state, time_sent, message

def send_acknowledgement(state):
    '''
    Sends acknowledgement to satellite following protocol b'XAA000'.
    X = acknowledgement, AA = MYID, 000 = padding
    Inputs: state (str)
    Returns: state (str)
    '''
    # Build and send acknowledgement message following protocol
    msg = b'X' + MYID + b'000'
    radio.send_bytes(msg)
    # Return state to hub idle after acknowledgement sent
    state = 'hub_idle'
    return state

def main():
    '''
    Main function controlling hub/satellite communication state machine.
    Handles configuration, measurement requests and satellite responses.
    '''
    # Configure radio and establish communication
    address = config_radiosetup(MYID, Device_ID, setup)
    sleep(100)
    # Send hello message to partner device
    say_hello(MYID)
    sleep(100)
    # Wait in config state until hello received from partner
    state = 'config'
    value = None
    while state == 'config':
        state = receive_hello(Device_ID, state)
        sleep(100)
    print("Communication established")

    # Hub state machine
    if state == 'hub_idle':
        print("State: Idle HUB")
        while True:
            # Initialise measurement variables
            measurement_unit = None
            value = None

            # Choose measurement using buttons
            measurement, state = choose_measurement(state)

            # Set acknowledgment boolean flag
            acknowledgment_sent = False

            # Send request and store time for resend check
            time_sent = send_request(measurement)
            state = 'hub_request'

            # Wait for reply, resend request if 1s passes
            while state == 'hub_request':
                if utime.ticks_diff(utime.ticks_ms(), time_sent) >= 1000:
                    print('No response received, resending request')
                    time_sent = send_request(measurement)
                state, value, measurement_unit = parse_message_hub(state, measurement)

            # Send acknowledgment to satellite
            state = send_acknowledgement(state)

            # Display measurement value 
            if measurement_unit == b'L':
                print('Approximate light level measured (Lux): ' + str(value))
                display.scroll('Approx lux: ' + str(value))
            elif measurement_unit == b'N':
                print('Approximate sound level measured (dB): ' + str(value))
                display.scroll('Approx dB: ' + str(value))
            elif measurement_unit == b'T':
                print('Approximate temperature measured (deg C): ' + str(value))
                display.scroll('Approx deg C: ' + str(value))
            else:
                print('Measurement unit is incorrectly sent')
            sleep(100)

            # Return to idle state for next measurement
            state = 'hub_idle'

    #State Solver for Sattelite
    if state == 'sat_idle':
        print("State: Idle SAT")
        display.show(Image.ALL_CLOCKS, wait=False, loop=True)
        while True:
            # Check for incoming messages from hub
            state, time_sent, message = parse_message_sat(state)
            # Wait for acknowledgement, resend measurement if 1s passes
            while state == 'sat_sent':
                if utime.ticks_diff(utime.ticks_ms(), time_sent) >= 1000:
                    print('No acknowledgement received, resending measurement')
                    send_measurement(message[2:3])
                    time_sent = utime.ticks_ms()
                state, time_sent, message = parse_message_sat(state)
            # Return to idle once acknowledgement received
            if state == 'sat_acknowledged':
                print('Acknowledgement received, returning to idle')
                state = 'sat_idle'

# Do not modify the below code, this makes sure your program runs properly!
if __name__ == "__main__":
    main()