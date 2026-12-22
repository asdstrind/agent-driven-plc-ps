"""PS16 loopback test server. Derived from Stage19_2/Lab/loopback.py."""

import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys
from time import perf_counter_ns
from uuid import uuid4

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"deps"))
import socket
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from asyncua.crypto.cert_gen import generate_private_key,generate_self_signed_app_certificate
from ipaddress import IPv4Address

from asyncua import Server, ua
from asyncua.crypto.permission_rules import User, UserRole
from asyncua.server.internal_server import InternalServer
from asyncua.server.internal_session import InternalSession, SessionState
from cryptography.x509.oid import ExtendedKeyUsageOID

SIMATIC_NAMESPACE = "http://www.siemens.com/simatic-s7-opcua"
APPLICATION_URI = "urn:warehouse:stage40:loopback"
APPLICATION_NAME = "Warehouse Stage 40 loopback"


class Audit:
    def __init__(self, stream):
        self.stream = stream
        self.run_id = uuid4().hex

    def __call__(self, event, **fields):
        record = {
            "event": event, "run_id": self.run_id,
            "utc": datetime.now(timezone.utc).isoformat(), "monotonic_ns": perf_counter_ns(),
            **fields,
        }
        print(json.dumps(record, ensure_ascii=False, allow_nan=False), file=self.stream, flush=True)


def scalar(data_value):
    value = data_value.Value.Value if data_value.Value else None
    if isinstance(value, float) and not isfinite(value):
        return str(value)
    return value


class AuditedSession(InternalSession):
    async def create_session(self, params, sockname=None):
        result = await super().create_session(params, sockname)
        cert = params.ClientCertificate
        self.iserver.audit("session_created", session=self.session_id.to_string(),
                           application_uri=params.ClientDescription.ApplicationUri,
                           application_name=params.ClientDescription.ApplicationName.Text,
                           client_certificate_sha256=sha256(cert).hexdigest() if cert else None,
                           peer=str(self.name), endpoint=params.EndpointUrl)
        return result

    def activate_session(self, params, peer_certificate):
        result = super().activate_session(params, peer_certificate)
        self.iserver.audit("session_activated", session=self.session_id.to_string(),
                           token_type=type(params.UserIdentityToken).__name__)
        return result

    async def close_session(self, delete_subs=True):
        if self.state != SessionState.Closed:
            self.iserver.audit("session_closed", session=self.session_id.to_string(),
                               was_active=self.is_activated())
        await super().close_session(delete_subs)

    def record_io(self, operation, requests, results):
        samples = []
        names = self.iserver.node_names
        for request, result in zip(requests, results):
            status = result.StatusCode if operation == "read" else result
            data = result if operation == "read" else request.Value
            name = names.get(request.NodeId)
            if name is not None and request.AttributeId == ua.AttributeIds.Value:
                samples.append({"signal": name, "status": status.name, "value": scalar(data)})
            elif request.NodeId.NamespaceIndex >= 2 and status.is_bad():
                samples.append({
                    "node_id": request.NodeId.to_string(), "attribute": int(request.AttributeId),
                    "status": status.name,
                })
        if samples:
            self.iserver.audit(f"client_{operation}", session=self.session_id.to_string(), samples=samples)

    async def read(self, params):
        results = await super().read(params)
        self.record_io("read", params.NodesToRead, results)
        return results

    async def write(self, params):
        results = await super().write(params)
        self.record_io("write", params.NodesToWrite, results)
        return results

    async def create_monitored_items(self, params):
        results = await super().create_monitored_items(params)
        names = self.iserver.node_names
        items = []
        for request, result in zip(params.ItemsToCreate, results):
            name = names.get(request.ItemToMonitor.NodeId)
            if name is not None:
                items.append({"signal": name, "status": result.StatusCode.name,
                              "requested_sampling_ms": request.RequestedParameters.SamplingInterval,
                              "revised_sampling_ms": result.RevisedSamplingInterval})
        if items:
            self.iserver.audit("client_monitored_items", session=self.session_id.to_string(), items=items)
        return results


class AuditedServer(InternalServer):
    def __init__(self, audit):
        super().__init__()
        self.audit = audit
        self.node_names = {}

    def create_session(self, name, user=User(role=UserRole.Anonymous), external=False):
        if not external:
            return super().create_session(name, user, external)
        return AuditedSession(self, self.aspace, self.subscription_service, name, user, external)


async def serve(args, stream, pki, exercise):
    audit = Audit(stream)
    server = Server(iserver=AuditedServer(audit))
    await server.init()
    endpoint = "opc.tcp://127.0.0.1:4842"
    server.set_endpoint(endpoint)
    server.set_server_name(APPLICATION_NAME)
    await server.set_application_uri(APPLICATION_URI)
    await server.get_node(ua.ObjectIds.Server_ServerArray).write_value([APPLICATION_URI])
    server.set_identity_tokens([ua.AnonymousIdentityToken])
    server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
    server.set_match_discovery_endpoint_url(False)
    server.set_match_discovery_client_ip(False)
    create_identity(pki, "server", APPLICATION_NAME, APPLICATION_URI,
                            ExtendedKeyUsageOID.SERVER_AUTH)
    cert_path = pki / "server.der"
    await server.load_certificate(cert_path)
    await server.load_private_key(pki / "server-key.pem")
    await server.register_namespace("http://opcfoundation.org/UA/DI/")
    namespace = SIMATIC_NAMESPACE
    index = await server.register_namespace(namespace)
    assert index == 3, f"Expected the PS16 namespace index to be 3, got {index}"
    memory = await server.nodes.objects.add_folder(ua.NodeId("Memory", index), ua.QualifiedName("Memory", index))
    nodes = {}
    for name, typ in TYPES.items():
        initial = False if typ == ua.VariantType.Boolean else 0 if typ == ua.VariantType.Int32 else 0.0
        node = await memory.add_variable(ua.NodeId(f'"{name}"', index), ua.QualifiedName(name, index),
                                         variant(name, initial))
        if name in FEEDBACK:
            await node.set_writable()
        nodes[name] = node
    server.iserver.node_names = {node.nodeid: name for name, node in nodes.items()}
    
    async with server:
        audit("listening", endpoint=endpoint, namespace=namespace, namespace_index=index,
              application_uri=APPLICATION_URI, server_certificate_sha256=sha256(cert_path.read_bytes()).hexdigest(),
               nodes={name: node.nodeid.to_string() for name, node in nodes.items()})
        await exercise(nodes,args,audit)
        audit("stopping", endpoint=endpoint)



def variant(name, value):
    return ua.Variant(value, TYPES[name])


def create_identity(directory, stem, name, uri, role):
    certfile = directory / (stem + ".der")
    keyfile = directory / (stem + "-key.pem")
    if certfile.exists() and keyfile.exists():
        return
    key = generate_private_key()
    dns_names = {"localhost", socket.gethostname()}
    san = [x509.UniformResourceIdentifier(uri), x509.IPAddress(IPv4Address("127.0.0.1")),
           *(x509.DNSName(name) for name in sorted(dns_names))]
    certificate = generate_self_signed_app_certificate(key, name, {}, san, [role], days=30)
    with keyfile.open("xb") as file:
        file.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                     serialization.NoEncryption()))
    with certfile.open("xb") as file:
        file.write(certificate.public_bytes(serialization.Encoding.DER))



from protocol import NODES,FROM_PS
TYPES={p["name"]:{"Real":ua.VariantType.Float,"Bool":ua.VariantType.Boolean,"DInt":ua.VariantType.Int32}[p["type"]] for p in NODES}
FEEDBACK=set(FROM_PS)
