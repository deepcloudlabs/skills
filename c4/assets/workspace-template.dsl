/*
 * Structurizr DSL starter workspace.
 * Replace the example "Online Store" content with the real system.
 * One model -> many views: define each element and relationship exactly once.
 */
workspace "Online Store" "C4 model of the Online Store." {

    model {
        # ---------------------------------------------------------------- people
        customer = person "Customer" "Buys products online."
        support = person "Support Agent" "Handles customer queries and refunds."

        # ------------------------------------------------------ in-scope system
        store = softwareSystem "Online Store" "Lets customers browse products, place orders and track deliveries." {

            spa = container "Storefront" "Product catalogue, basket and checkout UI running in the browser." "TypeScript, React" {
                tags "Web Browser"
            }
            backoffice = container "Back Office" "Order management UI for support staff." "TypeScript, React" {
                tags "Web Browser"
            }
            api = container "Orders API" "Provides catalogue, basket and order functionality via a JSON/HTTPS API." "Kotlin, Spring Boot" {
                orderController = component "Order Controller" "REST endpoints for placing and querying orders." "Spring MVC RestController"
                orderService = component "Order Service" "Validates orders and coordinates payment." "Spring Bean"
                paymentGateway = component "Payment Gateway" "Wraps the payment provider's API." "Spring Bean, Stripe SDK"
                orderRepository = component "Order Repository" "Persists orders." "Spring Data JPA"
            }
            worker = container "Fulfilment Worker" "Processes paid orders and sends notifications." "Kotlin"
            db = container "Orders Database" "Stores products, customers and orders." "PostgreSQL 16" {
                tags "Database"
            }
            queue = container "Order Events" "Carries OrderPaid events." "RabbitMQ" {
                tags "Queue"
            }
        }

        # ---------------------------------------------------- external systems
        payments = softwareSystem "Payment Provider" "Processes card payments (Stripe)." {
            tags "External"
        }
        email = softwareSystem "Email Service" "Sends transactional email (SendGrid)." {
            tags "External"
        }

        # --------------------------------------------------------- relationships
        # Declare at the lowest level; Structurizr implies system-level lines.
        customer -> spa "Browses products and places orders using" "HTTPS"
        support -> backoffice "Manages orders and refunds using" "HTTPS"

        spa -> orderController "Makes API calls to" "JSON/HTTPS"
        backoffice -> orderController "Makes API calls to" "JSON/HTTPS"
        orderController -> orderService "Delegates order handling to"
        orderService -> paymentGateway "Requests card payments via"
        orderService -> orderRepository "Saves and loads orders using"
        orderService -> queue "Publishes OrderPaid events to" "AMQP" {
            tags "Async"
        }
        paymentGateway -> payments "Charges cards using" "HTTPS/REST"
        orderRepository -> db "Reads from and writes to" "JDBC"

        worker -> queue "Consumes OrderPaid events from" "AMQP" {
            tags "Async"
        }
        worker -> email "Sends order confirmations using" "HTTPS/REST"
        email -> customer "Sends order confirmation emails to" "SMTP"

        # ------------------------------------------------------------ deployment
        production = deploymentEnvironment "Production" {
            deploymentNode "Customer's device" "" "Web browser" {
                containerInstance spa
            }
            deploymentNode "Amazon Web Services" "" "AWS" {
                deploymentNode "eu-west-1" "" "AWS region" {
                    alb = infrastructureNode "Load Balancer" "Terminates TLS and routes requests." "AWS ALB"
                    deploymentNode "EKS cluster" "" "Kubernetes 1.30" {
                        deploymentNode "orders-api" "" "Kubernetes Deployment" 3 {
                            apiInstance = containerInstance api
                        }
                        deploymentNode "fulfilment-worker" "" "Kubernetes Deployment" 2 {
                            containerInstance worker
                        }
                        deploymentNode "rabbitmq" "" "Kubernetes StatefulSet" {
                            containerInstance queue
                        }
                    }
                    deploymentNode "Amazon RDS" "" "PostgreSQL 16, Multi-AZ" {
                        containerInstance db
                    }
                    alb -> apiInstance "Forwards requests to" "HTTPS"
                }
            }
        }
    }

    views {
        properties {
            # Carry custom tag styles (External, Async, ...) into C4-PlantUML exports.
            "c4plantuml.tags" "true"
        }

        systemContext store "SystemContext" "System context diagram for the Online Store." {
            include *
            autoLayout lr
        }

        container store "Containers" "Container diagram for the Online Store." {
            include *
            autoLayout lr
        }

        component api "OrdersApiComponents" "Component diagram for the Orders API." {
            include *
            autoLayout lr
        }

        dynamic api "PlaceOrder" "How a customer places an order." {
            spa -> orderController "Submits order to" "JSON/HTTPS"
            orderController -> orderService "Delegates order handling to"
            orderService -> paymentGateway "Requests card payment via"
            paymentGateway -> payments "Charges card using" "HTTPS/REST"
            orderService -> orderRepository "Saves paid order using"
            orderRepository -> db "Inserts order into" "JDBC"
            orderService -> queue "Publishes OrderPaid event to" "AMQP"
            autoLayout lr
        }

        deployment store "Production" "ProductionDeployment" "Production deployment of the Online Store." {
            include *
            autoLayout lr
        }

        styles {
            element "Element" {
                color #ffffff
            }
            element "Person" {
                shape Person
                background #08427b
            }
            element "Software System" {
                background #1168bd
            }
            element "Container" {
                background #438dd5
            }
            element "Component" {
                background #85bbf0
                color #000000
            }
            element "External" {
                background #999999
            }
            element "Database" {
                shape Cylinder
            }
            element "Queue" {
                shape Pipe
            }
            element "Web Browser" {
                shape WebBrowser
            }
            element "Deployment Node" {
                background #ffffff
                color #000000
            }
            element "Infrastructure Node" {
                background #ffffff
                color #000000
            }
            relationship "Relationship" {
                style solid
            }
            relationship "Async" {
                style dashed
            }
        }
    }

    configuration {
        scope softwaresystem
    }
}
