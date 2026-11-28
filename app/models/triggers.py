from sqlalchemy import DDL


create_reviews_rating_func = DDL(
    """
    CREATE OR REPLACE FUNCTION recalc_product_rating()
    RETURNS TRIGGER AS $$
    DECLARE
        target_product_id UUID;
        avg_grade DOUBLE PRECISION;
    BEGIN
        IF (TG_OP = 'INSERT') THEN
            target_product_id := NEW.product_id;

        ELSIF (TG_OP = 'DELETE') THEN
            target_product_id := OLD.product_id;

        ELSIF (TG_OP = 'UPDATE') THEN
            IF (NEW.product_id IS DISTINCT FROM OLD.product_id)
            OR (NEW.grade IS DISTINCT FROM OLD.grade)
            OR (NEW.is_active IS DISTINCT FROM OLD.is_active)
            THEN
                -- Если product_id сменился — нужно пересчитать и старый, и новый
                IF NEW.product_id IS DISTINCT FROM OLD.product_id THEN
                    SELECT AVG(grade)
                    INTO avg_grade
                    FROM reviews
                    WHERE product_id = OLD.product_id AND is_active = TRUE;

                    UPDATE products
                    SET rating = COALESCE(avg_grade, 0)
                    WHERE id = OLD.product_id;
                END IF;

                target_product_id := NEW.product_id;
            ELSE
                RETURN NULL;
            END IF;
        END IF;

        SELECT AVG(grade)
        INTO avg_grade
        FROM reviews
        WHERE product_id = target_product_id AND is_active = TRUE;

        UPDATE products
        SET rating = COALESCE(avg_grade, 0)
        WHERE id = target_product_id;

        RETURN NULL;
    END;
    $$ LANGUAGE plpgsql;
    """
)

drop_reviews_rating_func = DDL(
    """
    DROP FUNCTION IF EXISTS recalc_product_rating();
    """
)

create_reviews_rating_trigger = DDL(
    """
    CREATE TRIGGER reviews_rating_trigger
        AFTER INSERT OR UPDATE OR DELETE ON reviews
        FOR EACH ROW
        EXECUTE FUNCTION recalc_product_rating();
    """
)

drop_reviews_rating_trigger = DDL(
    """
    DROP TRIGGER IF EXISTS reviews_rating_trigger ON reviews;
    """
)

create_set_updated_at_func = DDL(
    """
    CREATE OR REPLACE FUNCTION set_updated_at()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = now();
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """
)

drop_set_updated_at_func = DDL(
    """
    DROP FUNCTION IF EXISTS set_updated_at();
    """
)


def create_set_updated_at_triger_ddl(tablename: str) -> DDL:
    return DDL(
        f"""
        CREATE TRIGGER {tablename}_set_updated_at
        BEFORE UPDATE ON {tablename}
        FOR EACH ROW
        EXECUTE FUNCTION set_updated_at();
        """
    )


def drop_set_updated_at_triger_ddl(tablename: str) -> DDL:
    return DDL(
        f"""
        DROP TRIGGER IF EXISTS {tablename}_set_updated_at ON {tablename}; 
        """
    )
